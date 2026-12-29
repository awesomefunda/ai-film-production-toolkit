"""Exercise the local pipeline without an AI account using synthetic test patterns."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import film


ROOT = Path(__file__).resolve().parent


def cli(*args):
    subprocess.run([sys.executable, str(ROOT / "film.py"), *(str(a) for a in args)], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", default="outputs/smoke-demo", help="Fresh directory; existing files are never overwritten.")
    args = p.parse_args()
    target = Path(args.directory).resolve()
    cli("doctor")
    cli("init", target, "--title", "Local Technical Demo")
    config = film.read_json(target / "batch.json")
    config["output"] = {"width": 512, "height": 288, "fps": 24}
    config["style"] = "Technical test patterns (not a finished creative film)"
    for s in config["takes"]:
        s["dialogue"] = []
    config["speakers"] = {}
    (target / "batch.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    src = target / "media" / "source"
    takes = src / "takes"
    outputs = target / "outputs"
    for s, pattern in zip(config["takes"], ("testsrc2", "smptebars")):
        duration = film.duration(config, s)
        clip = takes / f"{s['id']}_v01.mp4"
        film.ff("-f", "lavfi", "-i", f"{pattern}=size=512x288:rate=24", "-t", duration,
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", clip)
    length = sum(film.duration(config, s) for s in config["takes"])
    # A single-frequency calibration signal, not music or narration.
    signal = src / "test-tone.wav"
    film.ff("-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", length,
            "-c:a", "pcm_s16le", signal)
    picture = outputs / "picture.mp4"
    master = outputs / "master.mp4"
    cli("plan", target / "batch.json")
    cli("stitch", target / "batch.json", "--selections", target / "selections.json", "--clips", takes, "--output", picture)
    cli("mix", "--picture", picture, "--bed", signal, "--output", master)
    cli("review", master, "--seconds", 4, "--output", outputs / "review.mp4")
    cli("audit", master)
    print(f"Demo passed: {master} (test patterns + calibration tone; no generation services used)")


if __name__ == "__main__":
    main()
