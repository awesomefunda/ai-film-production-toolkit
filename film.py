"""Local, provider-neutral video production and post-production tools."""
from __future__ import annotations
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*args, capture=False):
    return subprocess.run([str(x) for x in args], check=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None, text=capture)


def ff(*args):
    run("ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n", *args)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def probe(path):
    return json.loads(run("ffprobe", "-v", "error", "-show_format", "-show_streams",
                          "-of", "json", path, capture=True).stdout)


def video_info(path):
    p = probe(path)
    v = next((x for x in p["streams"] if x["codec_type"] == "video"), None)
    if v is None:
        raise ValueError(f"No video: {path}")
    return v, float(v.get("duration", p["format"]["duration"]))


def number(value, label, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError(f"{label} must be a finite number >= {minimum}.")
    return value


def manifest(path):
    c = read_json(path)
    shots = c["takes"]
    ids = [x["id"] for x in shots]
    if not shots or len(ids) != len(set(ids)):
        raise ValueError("Take IDs must be nonempty and unique.")
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", x) for x in ids):
        raise ValueError("Take IDs must be simple filename-safe identifiers.")
    number(c.get("start_seconds", 0), "start_seconds")
    default = c.get("take_seconds", 8)
    number(default, "take_seconds", .1)
    if "budget" in c:
        b = c["budget"]
        if not isinstance(b.get("unit"), str) or not b["unit"].strip():
            raise ValueError("budget.unit is required.")
        number(b["limit"], "budget.limit")
        number(b["estimated_cost_per_output"], "estimated_cost_per_output")
    out = c.get("output", {})
    for k, default_v in (("width", 1280), ("height", 720)):
        val = out.get(k, default_v)
        if type(val) is not int or val < 2 or val % 2:
            raise ValueError(f"output.{k} must be a positive even integer.")
    fps=number(out.get("fps", 24), "fps", 1)
    if fps>120:raise ValueError("fps must be at most 120.")
    speakers = c.get("speakers", {})
    if not isinstance(speakers, dict):
        raise ValueError("speakers must map speaker IDs to descriptions.")
    for s in shots:
        d = duration(c, s)
        if not s.get("visual"):
            raise ValueError(f"{s['id']}: missing visual description.")
        number(d, f"{s['id']} duration", .1)
        if d > 600:
            raise ValueError(f"{s['id']}: split takes longer than 600 seconds.")
        for line in dialogue(s):
            speaker = line["speaker"]
            if speaker not in speakers:
                raise ValueError(f"{s['id']}: unidentified speaker {speaker!r}.")
            a, b = line["start"], line["end"]
            number(a, "dialogue start"); number(b, "dialogue end")
            if not a < b <= d:
                raise ValueError(f"{s['id']}: dialogue must fit inside the take.")
            if not line["text"].strip():
                raise ValueError(f"{s['id']}: empty dialogue.")
        gen = generation(c,s)
        count = gen.get("outputs", c.get("generation", {}).get("outputs", 1))
        if type(count) is not int or count < 1:
            raise ValueError("generation.outputs must be a positive integer.")
        if "estimated_cost_per_output" in gen:
            number(gen["estimated_cost_per_output"], "take cost")
    return c


def duration(c, s):
    return s.get("duration_seconds", c.get("take_seconds", 8))


def dialogue(s):
    return s.get("dialogue", [])


def shot(c, take):
    x = next((s for s in c["takes"] if s["id"] == take), None)
    if x is None: raise ValueError(f"Unknown take: {take}")
    return x


def generation(c, s):
    return {**c.get("generation", {}), **s.get("generation", {})}


def estimate(c, s):
    b = c.get("budget")
    if b is None: return 0
    g = generation(c, s)
    return g.get("outputs", 1) * g.get("estimated_cost_per_output", b["estimated_cost_per_output"])


def inspect(c):
    t = c.get("start_seconds", 0)
    for s in c["takes"]:
        d = duration(c, s)
        print(f"{s['id']:16} {t:7.2f}-{t+d:7.2f}s  {s.get('scene', '')}")
        t += d
    print(f"Planned {len(c['takes'])} takes, {t-c.get('start_seconds',0):.2f}s.")
    if "budget" in c:
        b = c["budget"]; baseline = sum(estimate(c, s) for s in c["takes"])
        print(f"Estimated first-pass cost: {baseline:g} / {b['limit']:g} {b['unit']}. Verify actual provider prices.")
        if baseline > b["limit"]: raise ValueError("Estimated first-pass budget exceeds cap.")


def prompt(c, take):
    s = shot(c, take); g = generation(c, s); out = c.get("output", {})
    w, h = out.get("width",1280), out.get("height",720)
    print(f"{take} | {duration(c,s):g}s | {w}x{h} | {g.get('provider','any provider')} / {g.get('model','chosen model')} | {g.get('outputs',1)} output(s)")
    print(f"Project style: {c.get('style','Use the projectâ€™s approved visual style.')}")
    print(f"References: {s.get('reference','Approved cast, setting and prior continuity references')}")
    print(f"Picture: {s['visual']}")
    print(f"Production sound: {s.get('sound','Natural location ambience only')}")
    print(c.get("picture_rules","Prioritize motivated physical motion, clear continuity and natural camera movement. Avoid unintended text, logos, morphing, duplication and frozen action. Record dialogue and music separately."))
    for line in dialogue(s):
        desc = c["speakers"][line["speaker"]]
        print(f"Post-production dialogue [{line['start']:g}-{line['end']:g}s] {line['speaker']} ({desc}): {line['text']}")
        print(f"Delivery: {line.get('delivery','Natural, expressive performance.')}")


def make_parent(out):
    out = Path(out)
    if out.exists(): raise ValueError(f"Output exists; choose a new filename: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def selected_path(folder, key, selection):
    if type(selection) is int and selection > 0:
        name = f"{key}_v{selection:02}.mp4"
    elif isinstance(selection, str) and re.fullmatch(r"[^/\\:]+\.(mp4|mov|mkv|webm)", selection, re.I):
        name = selection
    else:
        raise ValueError(f"Invalid selection for {key}; use a positive version or a plain media filename.")
    if name.startswith("."):
        raise ValueError("Hidden/dot-path selections are not supported.")
    p = Path(folder)/name
    if not p.is_file(): raise ValueError(f"Missing selected clip: {p}")
    return p


def stitch(args):
    c = manifest(args.manifest); out = make_parent(args.output)
    selections = read_json(args.selections)
    fmt = c.get("output", {}); w,h,fps = fmt.get("width",1280),fmt.get("height",720),fmt.get("fps",24)
    expected = {s["id"] for s in c["takes"]}
    if set(selections) != expected: raise ValueError("Selections must contain exactly the manifest take IDs.")
    with tempfile.TemporaryDirectory(prefix="film-stitch-",dir=out.resolve().parent) as tmp:
        tmp = Path(tmp); parts = []
        for s in c["takes"]:
            k = s["id"]; d = duration(c,s); f = selected_path(args.clips,k,selections[k])
            _, actual = video_info(f)
            if abs(actual-d) > max(.1, 1/fps):
                raise ValueError(f"{f}: expected {d:g}s, got {actual:.3f}s. Trim input explicitly before stitching.")
            p = tmp/(k+".mp4")
            ff("-i",f,"-map","0:v:0","-vf",f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop_duration=0.2,trim=duration={d},setpts=PTS-STARTPTS","-t",d,"-an","-c:v","libx264","-preset","veryfast","-crf",18,"-pix_fmt","yuv420p","-video_track_timescale",90000,p)
            parts.append(p)
        lst = tmp/"concat.txt"
        lst.write_text("\n".join("file '"+p.as_posix().replace("'","'\\''")+"'" for p in parts),encoding="utf-8")
        ff("-f","concat","-safe",0,"-i",lst,"-c:v","copy","-movflags","+faststart",out)
    print(f"Picture-only workprint: {out} ({sum(duration(c,s) for s in c['takes']):.2f}s)")


def measure(path, lufs=-16, peak=-1.8):
    r=run("ffmpeg","-nostdin","-hide_banner","-nostats","-i",path,"-vn","-af",f"loudnorm=I={lufs}:TP={peak}:LRA=10:print_format=json","-f","null",os.devnull,capture=True)
    return json.loads(re.findall(r'\{\s*"input_i".*?\}',r.stderr,re.S)[-1])


def mix(args):
    out=make_parent(args.output); _,d=video_info(args.picture)
    if not args.voice and not args.bed:
        raise ValueError("Supply at least one aligned voice or bed stem.")
    if not -35<=args.lufs<=-10 or not -8<=args.true_peak<=-.1:
        raise ValueError("Supported target range: -35 to -10 LUFS, -8 to -0.1 dBTP.")
    graph=[]; inputs=["-i",args.picture]; labels=[]
    for filename,gain,highpass in [(args.voice,args.voice_db,True),(args.bed,args.bed_db,False)]:
        if not filename: continue
        if not math.isfinite(gain) or not -30<=gain<=12: raise ValueError("Stem gain must be -30 to +12 dB.")
        p=probe(filename); ad=float(p["format"]["duration"])
        if abs(ad-d)>.25: raise ValueError(f"{filename}: align stem to picture first (within 250 ms).")
        idx=len(labels)+1; inputs.extend(["-i",filename]); label=f"a{idx}"; labels.append(f"[{label}]")
        graph.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,"+("highpass=f=70," if highpass else "")+f"volume={gain}dB,apad,atrim=duration={d}[{label}]")
    if len(labels)>1: graph.append("".join(labels)+f"amix=inputs={len(labels)}:duration=first:normalize=0[a]")
    else: graph.append(labels[0]+"anull[a]")
    with tempfile.TemporaryDirectory(prefix="film-mix-",dir=out.resolve().parent) as tmp:
        premix=Path(tmp)/"premix.wav"
        ff(*inputs,"-filter_complex",";".join(graph),"-map","[a]","-c:a","pcm_f32le",premix)
        m=measure(premix,args.lufs,args.true_peak)
        if any(not math.isfinite(float(m[key])) for key in ("input_i","input_tp","input_lra","input_thresh","target_offset")):
            raise ValueError("Cannot normalize silent or invalid audio. Provide a non-silent stem or export picture only.")
        f=f"loudnorm=I={args.lufs}:TP={args.true_peak}:LRA=10:measured_I={{input_i}}:measured_TP={{input_tp}}:measured_LRA={{input_lra}}:measured_thresh={{input_thresh}}:offset={{target_offset}}:linear=true,aresample=48000".format(**m)
        ff("-i",args.picture,"-i",premix,"-map","0:v:0","-map","1:a:0","-c:v","copy","-af",f,"-c:a","aac","-b:a","256k","-t",d,"-movflags","+faststart",out)
    print(json.dumps({"output":str(out),"measurements":measure(out,args.lufs,args.true_peak)},indent=2))


def review(args):
    out=make_parent(args.output)
    number(args.start,"start"); number(args.seconds,"seconds",.1)
    # Fit within a review box, keeping vertical and horizontal aspect ratios.
    ff("-ss",args.start,"-i",args.input,"-t",args.seconds,"-vf","scale=960:960:force_original_aspect_ratio=decrease:force_divisible_by=2","-c:v","libx264","-crf",23,"-preset","veryfast","-c:a","aac","-b:a","128k","-movflags","+faststart",out)
    print(f"Review: {out}")


def audit(args):
    p=probe(args.input)
    data={"media":p,"loudness":measure(args.input) if any(s["codec_type"]=="audio" for s in p["streams"]) else None}
    print(json.dumps(data,indent=2))


def init_project(args):
    """Create a fresh, isolated project based on the generic manifest examples."""
    project = Path(args.directory)
    if project.exists():
        raise ValueError(f"Project already exists; choose a new directory: {project}")
    templates = Path(__file__).resolve().parent / "examples" / "generic"
    c = read_json(templates / "batch.json")
    card_config = read_json(templates / "credits.json")
    title = args.title or project.name.replace("-", " ").replace("_", " ")
    if not title.strip():
        raise ValueError("Project title must not be blank.")
    c["title"] = title
    card_config["cards"][0]["title"] = title
    project.mkdir(parents=True)
    (project / "media" / "source" / "takes").mkdir(parents=True)
    (project / "outputs").mkdir()
    for filename, data in [
        ("batch.json", c),
        ("credits.json", card_config),
        ("selections.json", read_json(templates / "selections.json")),
    ]:
        (project / filename).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (project / ".gitignore").write_text("/media/\n/outputs/\n*.env\n.env.*\n*ledger*.json\n", encoding="utf-8")
    print(f"Created {project}. Replace the sample shots, dialogue, budget, and credits with your own project details.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("doctor")
    a=sub.add_parser("init",help="Create an isolated starter project from the generic sample");a.add_argument("directory");a.add_argument("--title")
    a=sub.add_parser("plan");a.add_argument("manifest")
    a=sub.add_parser("prompt");a.add_argument("manifest");a.add_argument("take")
    a=sub.add_parser("stitch");a.add_argument("manifest");a.add_argument("--selections",required=True);a.add_argument("--clips",required=True);a.add_argument("--output",required=True)
    a=sub.add_parser("mix");a.add_argument("--picture",required=True);a.add_argument("--voice");a.add_argument("--bed");a.add_argument("--output",required=True);a.add_argument("--voice-db",type=float,default=0);a.add_argument("--bed-db",type=float,default=-4);a.add_argument("--lufs",type=float,default=-16);a.add_argument("--true-peak",type=float,default=-1.8)
    a=sub.add_parser("review");a.add_argument("input");a.add_argument("--start",type=float,default=0);a.add_argument("--seconds",type=float,default=64);a.add_argument("--output",required=True)
    a=sub.add_parser("audit");a.add_argument("input")
    import ledger, credits
    ledger.parser(sub)
    credits.parser(sub)
    args=p.parse_args()
    try:
        if args.cmd=="doctor":
            for exe in ["ffmpeg","ffprobe"]:
                if not shutil.which(exe):raise ValueError(f"{exe} not on PATH")
                print(run(exe,"-version",capture=True).stdout.splitlines()[0])
            enc=run("ffmpeg","-hide_banner","-encoders",capture=True).stdout
            if "libx264" not in enc or not re.search(r"\baac\b",enc):raise ValueError("FFmpeg must support libx264 and AAC encoders.")
            print(f"Python {sys.version.split()[0]}. No remote API credentials required.")
        elif args.cmd=="init":init_project(args)
        elif args.cmd=="plan":inspect(manifest(args.manifest))
        elif args.cmd=="prompt":prompt(manifest(args.manifest),args.take)
        elif args.cmd=="stitch":stitch(args)
        elif args.cmd=="mix":mix(args)
        elif args.cmd=="review":review(args)
        elif args.cmd=="audit":audit(args)
        elif args.cmd=="ledger":ledger.dispatch(args)
        elif args.cmd=="credits":credits.render(args)
    except (ValueError,KeyError,TypeError,ImportError,FileNotFoundError,subprocess.CalledProcessError) as e:
        p.exit(1,f"Error: {e}\n")


if __name__=="__main__":main()
