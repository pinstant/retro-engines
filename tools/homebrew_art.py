"""Fixed Pinstant box families. Inputs are sourced/generated art, never guessed logos.

layout.json: system, art, wordmark, author; optional fill, center, label.
Paths are relative to the game directory. Generated masters need provenance too.
"""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
RESAMPLE = Image.Resampling.LANCZOS
PALETTES = {
    'gba': ('#d9d9e0', '#252139', '#463883'),
    'pce': ('#faf8f0', '#20232b', '#ee263c'),
    'lynx': ('#151515', '#f5edd7', '#d6af55'),
    'sg1000': ('#f4f3ed', '#20232b', '#e32832'),
    'ngpc': ('#f6f5ef', '#232045', '#1656ac'),
}


def font(size):
    return ImageFont.truetype(str(ROOT / 'artwork/fonts/PlusJakartaSans.ttf'), size)


def text(im, message, y, size, fill, x=None, width=None):
    d = ImageDraw.Draw(im)
    available = width or im.width - 44
    while size > 8 and d.textbbox((0, 0), message, font=font(size))[2] > available:
        size -= 1
    f = font(size)
    b = d.textbbox((0, 0), message, font=f)
    d.text(((im.width-b[2])//2 if x is None else x, y-b[1]), message, font=f, fill=fill)


def place(im, art, box, fit=False, center=(.5, .5)):
    x, y, x2, y2 = map(int, box)
    if fit:
        a = ImageOps.fit(art, (x2-x, y2-y), RESAMPLE, centering=center)
    else:
        a = ImageOps.contain(art, (x2-x, y2-y), RESAMPLE)
    im.alpha_composite(a.convert('RGBA'), (x+(x2-x-a.width)//2, y+(y2-y-a.height)//2))


def system_mark(system):
    mark = Image.open(ROOT / 'artwork/systems' / system / 'original.png').convert('RGBA')
    return mark.crop(mark.getchannel('A').getbbox())


def render(project, spec):
    system = spec['system']
    bg, ink, accent = PALETTES[system]
    art = Image.open(project / spec['art']).convert('RGBA')
    if spec.get('crop'):
        art = art.crop(spec['crop'])
    mark = Image.open(project / spec['wordmark']).convert('RGBA')
    mark = mark.crop(mark.getchannel('A').getbbox())
    mark.thumbnail((1280, 400), RESAMPLE)
    # Thumbnail resampling can leave transparent border pixels: trim last.
    mark = mark.crop(mark.getchannel('A').getbbox())
    badge = system_mark(system)
    media = project / 'media'
    media.mkdir(exist_ok=True)
    mark.save(media / 'logo.png')
    center = tuple(spec.get('center', [.5, .5]))

    cover = Image.new('RGBA', (600, 900), bg)
    d = ImageDraw.Draw(cover)
    if system == 'gba':
        d.rectangle((0, 0, 95, 900), fill='#c2c1cf')
        d.line((95, 0, 95, 900), fill=accent, width=4)
        place(cover, badge.rotate(90, expand=True), (20, 60, 75, 820))
        if not spec.get('art_has_title'):
            place(cover, mark, (125, 30, 575, 190))
        picture = (115, 65, 580, 775) if spec.get('art_has_title') else (115, 215, 580, 775)
        credit_x, credit_width = 115, 465
    else:
        d.rectangle((0, 0, 600, 12), fill=accent)
        if system == 'sg1000':
            d.rectangle((0, 18, 600, 164), fill=accent)
            d.rectangle((32, 35, 568, 147), fill=bg)
        if system == 'ngpc':
            d.rectangle((0, 0, 18, 900), fill=accent)
        place(cover, badge, (55, 35, 545, 155))
        d.line((25, 177, 575, 177), fill=accent, width=3)
        place(cover, mark, (35, 195, 565, 310))
        picture = (25, 330, 575, 790)
        credit_x, credit_width = 25, 550
    place(cover, art, picture, spec.get('fill', True), center)
    d.line((credit_x, 815, credit_x+credit_width, 815), fill=accent, width=2)
    text(cover, spec['author'], 835, 19, ink, credit_x, credit_width)
    text(cover, 'PINSTANT / ' + spec.get('label', 'HOMEBREW'), 871, 12, accent, credit_x, credit_width)
    cover.convert('RGB').save(media / 'cover.png', optimize=True)

    card = Image.new('RGBA', (1280, 720), bg)
    place(card, art, (440, 0, 1280, 720), True, center)
    ImageDraw.Draw(card).rectangle((438, 0, 443, 720), fill=accent)
    place(card, badge, (35, 45, 405, 175))
    place(card, mark, (30, 280, 410, 455))
    label = Image.new('RGBA', (440, 720))
    text(label, spec['author'], 605, 21, ink)
    text(label, spec.get('label', 'HOMEBREW'), 655, 17, accent)
    card.alpha_composite(label)
    card.convert('RGB').save(media / 'card.png', optimize=True)

    icon = Image.new('RGBA', (512, 512), bg)
    place(icon, art, (0, 0, 512, 345), True, center)
    ImageDraw.Draw(icon).line((0, 347, 512, 347), fill=accent, width=4)
    place(icon, mark, (20, 365, 492, 490))
    icon.convert('RGB').save(media / 'icon.png', optimize=True)
    hero = Image.new('RGBA', (1920, 620), bg)
    place(hero, art, (660, 0, 1920, 620), True, center)
    hero.convert('RGB').save(media / 'hero.png', optimize=True)
    print(project.relative_to(ROOT), system, 'five assets rendered')


if __name__ == '__main__':
    for config in sorted((ROOT / 'games').glob('*/artwork/layout.json')):
        render(config.parents[1], json.loads(config.read_text(encoding='utf-8')))
