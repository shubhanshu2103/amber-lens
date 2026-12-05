"""Assemble the demo video: each scene's recorded frames with its voice track, then all scenes in order (not part of CI).

    python scripts/video/assemble.py VOICE_DIR FRAMES_DIR OUT_MP4

Needs ffmpeg. Output: 1920x1080, 30 fps, H.264 + AAC, MP4.
"""

import json
import subprocess
import sys
from pathlib import Path

LEAD, TAIL = 0.2, 1.0  # as in record.py


def run(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


def main(voice: Path, frames: Path, out: Path) -> None:
    parts = []
    for spec in json.loads((voice / "scenes.json").read_text(encoding="utf-8")):
        length = LEAD + spec["seconds"] + TAIL
        part = frames / f"{spec['id']}.mp4"
        video = (f"[0:v]fps=30,scale=1920:1080:flags=lanczos,format=yuv420p,"
                 f"fade=in:st=0:d=0.2,fade=out:st={length - 0.25:.2f}:d=0.25[v]")
        audio = f"[1:a]aresample=48000,adelay={int(LEAD * 1000)}:all=1,apad,atrim=0:{length:.2f}[a]"
        run(["-f", "concat", "-safe", "0", "-i", str(frames / spec["id"] / "frames.txt"), "-i", str(voice / f"{spec['id']}.mp3"),
             "-filter_complex", f"{video};{audio}", "-map", "[v]", "-map", "[a]", "-t", f"{length:.2f}",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-ac", "2", str(part)])
        parts.append(part)
    listing = frames / "parts.txt"
    listing.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
    run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(out)])
    print(f"{out}: {sum(LEAD + s['seconds'] + TAIL for s in json.loads((voice / 'scenes.json').read_text())):.1f} s")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
