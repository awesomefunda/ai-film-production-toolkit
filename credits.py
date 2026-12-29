"""Optional title and credit card renderer. Requires Pillow and a local font."""
from pathlib import Path
import tempfile
import film


def render(args):
    from PIL import Image, ImageDraw, ImageFont
    cfg=film.read_json(args.cards)
    w,h=cfg.get("width",1280),cfg.get("height",720)
    fps=cfg.get("fps",24)
    if type(w) is not int or type(h) is not int or min(w,h)<240 or w%2 or h%2:
        raise ValueError("Credit dimensions must be even integers >=240.")
    film.number(fps,"fps",1)
    if fps>120:raise ValueError("fps must be <=120.")
    if not cfg.get("cards"):raise ValueError("At least one credit card is required.")
    fontpath=Path(args.font)
    if not fontpath.is_file():raise ValueError("Provide a valid local TTF/OTF font.")
    output=film.make_parent(args.output)
    with tempfile.TemporaryDirectory(prefix="credits-",dir=output.resolve().parent) as tmp:
        tmp=Path(tmp); parts=[]
        for i,c in enumerate(cfg["cards"]):
            duration=film.number(c.get("duration_seconds",8),"card duration",2)
            size=min(w,h); font=ImageFont.truetype(str(fontpath),int(size*.068))
            body=ImageFont.truetype(str(fontpath),int(size*.043))
            im=Image.new("RGBA",(w,h),(9,19,25,180));d=ImageDraw.Draw(im)
            x=int(w*.08);y=int(h*.16);maxw=w-2*x
            def paragraph(text,f,color,spacing):
                nonlocal y
                line=""
                for word in text.split():
                    z=(line+" "+word).strip()
                    if d.textlength(z,font=f)>maxw and line:
                        d.text((x,y),line,font=f,fill=color);y+=spacing;line=word
                    else:line=z
                    if d.textlength(line,font=f)>maxw:raise ValueError("A credit card word is too wide.")
                if line:
                    d.text((x,y),line,font=f,fill=color);y+=spacing
                if y>h*.90:raise ValueError(f"Credit card {i+1} has too much text.")
            paragraph(c["title"],font,(255,224,159,255),int(size*.09));y+=int(size*.04)
            for t in c.get("lines",[]):
                paragraph(t,body,(255,255,248,255),int(size*.058));y+=int(size*.025)
            p=tmp/f"card{i:03}.png";im.save(p)
            part=tmp/f"part{i:03}.mp4"
            fade=min(.5,duration/5)
            if c.get("clip"):
                clip=film.selected_path(args.clips,str(i),c["clip"])
                _,actual=film.video_info(clip)
                speed=min(1,actual/duration)
                vf=f"[0:v]setpts=PTS/{speed},fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[bg];[bg][1:v]overlay=0:0,tpad=stop_mode=clone:stop_duration=0.2,trim=duration={duration},fade=in:st=0:d={fade},fade=out:st={duration-fade}:d={fade}[v]"
                inputs=["-i",clip,"-loop","1","-framerate",fps,"-i",p]
            else:
                vf=f"[0:v][1:v]overlay=0:0,fade=in:st=0:d={fade},fade=out:st={duration-fade}:d={fade}[v]"
                inputs=["-f","lavfi","-i",f"color=c=0x091319:s={w}x{h}:r={fps}","-loop","1","-framerate",fps,"-i",p]
            film.ff(*inputs,"-filter_complex_threads",2,"-filter_complex",vf,"-map","[v]","-an","-t",duration,"-c:v","libx264","-preset","veryfast","-crf",19,"-pix_fmt","yuv420p","-video_track_timescale",90000,part)
            parts.append(part)
        lst=tmp/"concat.txt";lst.write_text("\n".join("file '"+p.as_posix().replace("'","'\\''")+"'" for p in parts),encoding="utf-8")
        film.ff("-f","concat","-safe",0,"-i",lst,"-c:v","copy",output)
    print(f"Credit sequence (picture only): {output}")


def parser(sub):
    p=sub.add_parser("credits",help="Render configurable title/fact/credit cards; optional Pillow")
    p.add_argument("cards");p.add_argument("--clips",required=True);p.add_argument("--font",required=True);p.add_argument("--output",required=True)
