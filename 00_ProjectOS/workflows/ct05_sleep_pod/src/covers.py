"""Compose the wide and upright episode jackets individually, from the bed tableau."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from episode import ROOT


def font(file, size, idx=0):
    return ImageFont.truetype(file, size, index=idx)


def main():
    art = Image.open(ROOT / "art/crowded.png").convert("RGB")
    serif = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
    sans = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    for wide, size in [(True, (1920,1080)), (False, (1600,1200))]:
        w,h = size
        # The 4:3 jacket shows the complete group at its original aspect ratio. The quilt
        # continues to the foot of the jacket where the title has its own space.
        if wide:
            frame = ImageOps.fit(art,size,method=Image.Resampling.LANCZOS)
        else:
            picture = art.resize((w, round(art.height*w/art.width)),Image.Resampling.LANCZOS)
            frame = Image.new("RGB",size)
            frame.paste(picture,(0,0))
            continuation = picture.crop((0,picture.height-110,w,picture.height))
            frame.paste(ImageOps.flip(continuation).resize((w,h-picture.height)), (0,picture.height))
        pixels = np.asarray(frame).astype(np.float32)
        axis = np.arange(h) / h
        shade = np.interp(axis, [.0,.49,.63,.75,.91,1], [0,0,.03,.29,.82,.95] if wide else [0,0,.12,.64,.93,.99])[:,None,None]
        frame = Image.fromarray(np.uint8(pixels*(1-shade) + np.array([45,26,43])[None,None,:]*shade))
        d=ImageDraw.Draw(frame)
        cream="#fff0cf"; gold="#f4be79"; peach="#f4d6b9"
        if wide:
            x=93; base=1002
            d.line((x,763,x+56,763), fill=gold, width=4)
            d.text((x+72,760),"百合与 AI",font=font(sans,31,2),anchor="lm",fill=cream,stroke_width=1,stroke_fill="#52393c")
            f1=font(serif,101,2);f2=font(serif,155,2)
            d.text((x,base),"今晚只能",font=f1,anchor="ls",fill=cream,stroke_width=2,stroke_fill="#573947")
            xx=x+d.textlength("今晚只能",font=f1)+26
            d.text((xx,base),"双人休眠",font=f2,anchor="ls",fill=gold,stroke_width=2,stroke_fill="#56323a")
        else:
            x=78
            d.line((x,801,x+50,801), fill=gold,width=4)
            d.text((x+66,799),"百合与 AI",font=font(sans,31,2),anchor="lm",fill=cream,stroke_width=1,stroke_fill="#52393c")
            d.text((x,958),"今晚只能",font=font(serif,92,2),anchor="ls",fill=cream,stroke_width=2,stroke_fill="#573947")
            d.text((x-4,1125),"双人休眠",font=font(serif,159,2),anchor="ls",fill=gold,stroke_width=2,stroke_fill="#56323a")
            d.line((873,1096,1508,1096),fill="#b88d7a",width=2)
        name="16x9" if wide else "4x3"
        frame.save(ROOT/"covers"/f"CT-05__SLEEP-POD__COVER__V01-{name}.jpg",quality=94,subsampling=0,optimize=True)


if __name__=="__main__":
    main()
