"""Fixed Flash packaging, rendered as SVG from retained artwork and wordmarks.

python tools/swf_art.py games/swf-ending
Rasterise the generated SVGs at intrinsic size to RGB PNG (logo: RGBA).
No installed fonts or network services are used by the renderer.
"""
from pathlib import Path
import base64, json, argparse
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FONT = TTFont(ROOT/'artwork/fonts/PlusJakartaSans.ttf')
if 'fvar' in FONT:
    FONT = instantiateVariableFont(FONT, {'wght': 700})
GLYPHS = FONT.getGlyphSet()

def data(path):
    return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()

def text(message, x, y, size, fill='#fff', tracking=0, max_width=None):
    advance=0; paths=[]
    for char in message:
        name=FONT.getBestCmap()[ord(char)];pen=SVGPathPen(GLYPHS);GLYPHS[name].draw(pen)
        paths.append(f'<path d="{pen.getCommands()}" transform="translate({advance},0)"/>')
        advance+=FONT['hmtx'][name][0]+tracking*FONT['head'].unitsPerEm
    k=size/FONT['head'].unitsPerEm
    if max_width and advance*k>max_width:
        k=max_width/advance
    return f'<g fill="{fill}" transform="translate({x},{y}) scale({k},-{k})">'+''.join(paths)+'</g>'

def fit(path,x,y,w,h,focus=(.5,.5)):
    with Image.open(path) as image: iw,ih=image.size
    scale=max(w/iw,h/ih);dw,dh=iw*scale,ih*scale
    return (f'<svg x="{x}" y="{y}" width="{w}" height="{h}" overflow="hidden">'
            f'<image href="{data(path)}" x="{-(dw-w)*focus[0]}" y="{-(dh-h)*focus[1]}" width="{dw}" height="{dh}"/></svg>')

def svg(w,h,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'

def render(project):
    spec=json.loads((project/'artwork/layout.json').read_text())
    identity=ROOT/'artwork/systems/swf'
    identity_spec=json.loads((identity/'source.json').read_text())
    art=project/spec['art'];mark=identity/identity_spec.get('preferred', 'original.png')
    out=project/'artwork/rendered';out.mkdir(exist_ok=True)
    title=spec['title'].upper();author=spec['author'].upper()
    wordmark=project/spec['wordmark'] if spec.get('wordmark') else None
    def frame(w,h):
        return (f'<rect width="{w}" height="{h}" fill="#f7f6f2"/>'
                f'<image href="{data(mark)}" x="24" y="14" width="200" height="60"/>'
                f'<rect y="88" width="{w}" height="8" fill="#d82924"/>')
    for kind,w,h in [('cover',600,900),('card',1280,720)]:
        bottom=820 if kind=='cover' else 652
        templates=ROOT/'artwork/systems/swf/templates';templates.mkdir(exist_ok=True)
        # Transparent artwork aperture; all SWF games share these exact positions.
        chrome=frame(w,h).replace(f'<rect width="{w}" height="{h}" fill="#f7f6f2"/>',
                                 f'<rect width="{w}" height="96" fill="#f7f6f2"/><rect y="{bottom}" width="{w}" height="{h-bottom}" fill="#f7f6f2"/>')
        (templates/f'{kind}.svg').write_text(svg(w,h,chrome+f'<rect y="{bottom}" width="{w}" height="4" fill="#d82924"/>'))
        body=frame(w,h)+fit(art,0,96,w,bottom-96,spec.get('focus',{}).get(kind,(.5,.5)))
        if wordmark:
            body+=f'<image href="{data(wordmark)}" x="36" y="126" width="{w-72}" height="160" preserveAspectRatio="xMinYMid meet"/>'
        else:
            body+=text(title,36 if kind=='cover' else 48,208 if kind=='cover' else 230,80 if kind=='cover' else 118,tracking=-.025,max_width=w-96)
        body+=f'<rect y="{bottom}" width="{w}" height="4" fill="#d82924"/>'
        body+=text(author,28,bottom+48,19 if kind=='cover' else 22,'#333139',.04,max_width=w-56)
        (out/f'{kind}.svg').write_text(svg(w,h,body))
    # Heroes remain free of platform chrome and title; the dashboard supplies those.
    body='<rect width="1920" height="620" fill="#101113"/>'+fit(art,840,0,1080,620,spec.get('focus',{}).get('hero',(.5,.5)))
    body+='<defs><linearGradient id="fade"><stop stop-color="#101113"/><stop offset="1" stop-color="#101113" stop-opacity="0"/></linearGradient></defs><rect x="840" width="380" height="620" fill="url(#fade)"/>'
    (out/'hero.svg').write_text(svg(1920,620,body))
    body=fit(art,0,0,512,512,spec.get('focus',{}).get('icon',(.5,.5)))+f'<rect width="148" height="52" fill="#f7f6f2"/><image href="{data(mark)}" x="10" y="7" width="128" height="38.4"/>'
    (out/'icon.svg').write_text(svg(512,512,body))
    if wordmark:
        with Image.open(wordmark) as image: iw,ih=image.size
        k=min(1100/iw,300/ih);w=round(iw*k);h=round(ih*k)
        (out/'logo.svg').write_text(svg(w,h,f'<image href="{data(wordmark)}" width="{w}" height="{h}"/>'))
        return
    # The title treatment is paths, with no host-font dependency or fake original mark.
    bounds=[];advance=0
    for c in title:
        name=FONT.getBestCmap()[ord(c)];pen=BoundsPen(GLYPHS);GLYPHS[name].draw(pen)
        if pen.bounds: bounds.append((pen.bounds[0]+advance,pen.bounds[1],pen.bounds[2]+advance,pen.bounds[3]))
        advance+=FONT['hmtx'][name][0]-.025*FONT['head'].unitsPerEm
    x0=min(b[0] for b in bounds);y0=min(b[1] for b in bounds);x1=max(b[2] for b in bounds);y1=max(b[3] for b in bounds)
    k=min(1100/(x1-x0),300/(y1-y0));w=round((x1-x0)*k+2);h=round((y1-y0)*k+2)
    (out/'logo.svg').write_text(svg(w,h,text(title,1-x0*k,1+y1*k,k*FONT['head'].unitsPerEm,tracking=-.025)))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path);a=p.parse_args();render(a.project)
