"""Generate the approved two-line cover; caller supplies its own base and font."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops

def make(base,font,top,bottom,output):
    base=Path(base);output=Path(output)
    if output.exists() or base.resolve()==output.resolve():raise ValueError('Choose a new output; never replace the base image')
    im=Image.open(base).convert('RGBA')
    if im.size!=(1080,1920):raise ValueError('This profile requires a 1080x1920 base; prepare a deliberate resized copy first')
    texts=[top,bottom]
    if not all(texts):raise ValueError('Both title lines are required')
    for size in range(150,39,-1):
        f=ImageFont.truetype(str(font),size);bs=[f.getbbox(t) for t in texts]
        if max(b[2]-b[0] for b in bs)<=1014 and sum(b[3]-b[1] for b in bs)+18<=264:break
    else:raise ValueError('Title does not fit; use shorter line breaks')
    y=1023+(307-sum(b[3]-b[1] for b in bs)-18)//2
    glyph=Image.new('RGBA',im.size);near=Image.new('L',im.size);far=near.copy()
    for text,b,color in zip(texts,bs,['#FFFFFF','#FFD800']):
        x=round(540-(b[0]+b[2])/2);dy=y-b[1]
        ImageDraw.Draw(near).text((x+2,dy+3),text,font=f,fill=255,stroke_width=7)
        ImageDraw.Draw(far).text((x+7,dy+9),text,font=f,fill=255,stroke_width=9)
        ImageDraw.Draw(glyph).text((x,dy),text,font=f,fill=color);y+=b[3]-b[1]+18
    shadow=Image.new('RGBA',im.size,'black')
    shadow.putalpha(ImageChops.screen(near.filter(ImageFilter.GaussianBlur(4)),far.filter(ImageFilter.GaussianBlur(6))).point(lambda a:round(a*.68)))
    result=Image.alpha_composite(Image.alpha_composite(im,shadow),glyph).convert('RGB')
    output.parent.mkdir(parents=True,exist_ok=True);result.save(output,quality=98,subsampling=0)
    return {'output':str(output),'size':size,'canvas':[1080,1920],'font':str(font),'shadow_opacity':.68}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base',required=True);ap.add_argument('--font',required=True)
    ap.add_argument('--up',required=True);ap.add_argument('--down',required=True);ap.add_argument('--out',required=True)
    args=ap.parse_args();print(json.dumps(make(args.base,args.font,args.up,args.down,args.out),ensure_ascii=False))

if __name__=='__main__':main()
