"""Extend the established geometric engine identity with original console marks."""
from pathlib import Path
from PIL import Image, ImageDraw
from homebrew_art import ROOT, PALETTES, place, system_mark, text


def illustration():
    im = Image.new('RGBA', (1000, 650))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((155, 95, 845, 540), radius=35, fill='#242735', outline='#d7bb74', width=6)
    d.rectangle((250, 130, 750, 295), fill='#373b4a')
    for x in range(295, 730, 42):
        d.line((x, 157, x, 265), fill='#505668', width=9)
    d.rounded_rectangle((230, 332, 770, 475), radius=12, fill='#131721', outline='#666e87', width=2)
    for x in range(275, 740, 35):
        d.rectangle((x, 540, x+18, 573), fill='#d7bb74')
    d.line((185, 600, 815, 600), fill='#5e6b8c', width=3)
    return im


def main():
    art = illustration()
    for system in PALETTES:
        folder = ROOT / 'engines' / system / 'media'
        folder.mkdir(parents=True, exist_ok=True)
        badge = system_mark(system)
        badge.thumbnail((1280, 400), Image.Resampling.LANCZOS)
        badge = badge.crop(badge.getchannel('A').getbbox())
        badge.save(folder / 'logo.png')
        for kind, size in {'icon': (512,512), 'card': (1280,720),
                           'cover': (600,900), 'hero': (1920,620)}.items():
            w, h = size
            im = Image.new('RGBA', size, '#10131f')
            if kind == 'hero':
                place(im, art, (790, 15, 1810, 600))
            else:
                # Console marks keep their source colours on a neutral light
                # plate; this also protects the dark NGPC lettering's contrast.
                d = ImageDraw.Draw(im)
                plate = (20, 22, w-20, int(h*.24))
                d.rounded_rectangle(plate, radius=10, fill='#eeede7')
                place(im, badge, (38, 40, w-38, int(h*.24)-18))
                place(im, art, (0, int(h*.27), w, int(h*.80)))
                text(im, 'CARTRIDGE ENGINE', int(h*.86), min(32, int(w*.04)), '#d7bb74')
            im.convert('RGB').save(folder / (kind + '.png'), optimize=True)
        target = folder / 'systems' / system
        target.mkdir(parents=True, exist_ok=True)
        for name in ['icon', 'hero', 'card', 'logo']:
            (target / (name+'.png')).write_bytes((folder / (name+'.png')).read_bytes())
        print(system, 'engine and system media rendered')


if __name__ == '__main__':
    main()
