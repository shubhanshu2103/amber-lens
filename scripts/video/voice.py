"""Voice for the demo video: one MP3 per scene of docs/pitch/video_narration.md, plus scenes.json with durations.

    python scripts/video/voice.py OUT_DIR [VOICE]

Needs edge-tts and ffprobe. The voice is a separate track, so it can be re-recorded per scene and swapped in.
"""

import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

import edge_tts

NARRATION = Path(__file__).resolve().parents[2] / "docs" / "pitch" / "video_narration.md"


def scenes(text: str) -> list[dict]:
    """Each '### ' heading is a scene: its label, the spoken paragraph and the 'Caption:' line."""
    out = []
    for block in text.split("\n### ")[1:]:
        label, _, body = block.partition("\n")
        body = body.split("\n## ")[0]
        caption = re.search(r"^Caption: (.+)$", body, re.MULTILINE)
        spoken = " ".join(line for line in body.splitlines() if line and not line.startswith("Caption:"))
        out.append({"id": f"s{len(out) + 1:02d}", "label": label.strip(), "text": spoken,
                    "caption": caption.group(1).strip() if caption else ""})
    return out


def duration(path: Path) -> float:
    probe = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    return float(subprocess.run(probe, capture_output=True, text=True, check=True).stdout)


async def main(out: Path, voice: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    found = scenes(NARRATION.read_text(encoding="utf-8"))
    for s in found:
        mp3 = out / f"{s['id']}.mp3"
        await edge_tts.Communicate(s["text"], voice, rate="+10%").save(str(mp3))
        s["seconds"] = round(duration(mp3), 2)
    (out / "scenes.json").write_text(json.dumps(found, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(found)} scenes, {sum(s['seconds'] for s in found):.1f} s of voice")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "en-IN-NeerjaNeural"))
