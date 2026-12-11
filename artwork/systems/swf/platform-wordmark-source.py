"""Original category wordmark, inspired by the Flash era; transparent dashboard PNG."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math
R=Path(__file__).resolve().parents[1]
OUT=R/'media'/'systems'/'swf'
FONT=Path(r'C:\Windows\Fonts\arialbi.ttf')
def font(z):return ImageFont.truetype(str(FONT),z)
def build(light_background=False):
    # 2x supersampling for clean edges at both header size and full resolution.
    k=2;w,h=960,260
    im=Image.new('RGBA',(w*k,h*k));d=ImageDraw.Draw(im)
    # Seven deliberately asymmetric rounded rays; vintage orange-to-red palette
    # and a small central medallion with an original negative-space lightning cut.
    cx,cy=128,130
    for angle,length,thick,color in [(-146,83,7,'#ffbc20'),(-116,91,10,'#ffa51c'),(-82,97,13,'#ff8d1b'),(-44,95,17,'#f97422'),(-8,94,21,'#f05a25'),(35,93,25,'#e63929'),(78,87,29,'#ce1728'),(145,82,25,'#b91b2a')]:
        a=math.radians(angle);r=47
        p=(round((cx+math.cos(a)*r)*k),round((cy+math.sin(a)*r)*k));q=(round((cx+math.cos(a)*length)*k),round((cy+math.sin(a)*length)*k))
        d.line((p,q),fill=color,width=thick*k)
        for x,y in (p,q):d.ellipse((x-thick*k/2,y-thick*k/2,x+thick*k/2,y+thick*k/2),fill=color)
    # Soft gradient red center with simple bevel-free sharp lightning glyph.
    rr=48*k;mx,my=cx*k,cy*k
    pix=im.load()
    for y in range(my-rr,my+rr+1):
        for x in range(mx-rr,mx+rr+1):
            s=((x-mx)**2+(y-my)**2)**.5/rr
            if s<=1:
                t=(y-(my-rr))/(2*rr);a=min(255,round((1-s)*rr*255))
                pix[x,y]=(int(247-64*t),int(98-77*t),int(47-15*t),a)
    bolt=[(cx+6,cy-37),(cx+29,cy-37),(cx+8,cy-5),(cx+28,cy-5),(cx-15,cy+39),(cx-5,cy+7),(cx-27,cy+7)]
    d.polygon([(x*k,y*k) for x,y in bolt],fill='#fff7e9')
    # Emphasis on the word, not a copied vendor brand signature.
    text='FLASH';f=font(188*k);bb=f.getbbox(text)
    glyph=Image.new('RGBA',(bb[2]-bb[0]+4,bb[3]-bb[1]+4));ImageDraw.Draw(glyph).text((2-bb[0],2-bb[1]),text,font=f,fill=(43,39,44,255) if light_background else (248,247,242,255))
    # Wider letterforms echo early-2000s signage while keeping high contrast.
    glyph=glyph.resize((660*k,158*k),Image.Resampling.LANCZOS)
    im.alpha_composite(glyph,(252*k,39*k))
    # Thin sunset accent beneath the letters; no enclosing pill or box.
    for x in range(257*k,903*k):
        t=(x-257*k)/(646*k);d.line((x,215*k,x,219*k),fill=(int(255-40*t),int(170-143*t),int(22+12*t),255))
    im=im.resize((w,h),Image.Resampling.LANCZOS)
    # Preserve modest breathing room around the art, including in cropped UI.
    return im
if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    im=build();im.save(OUT/'logo.png')
    preview=Image.new('RGB',(960,260),(25,27,36));preview.paste(im,(0,0),im);preview.save(R/'build'/'flash-wordmark-preview.png')
