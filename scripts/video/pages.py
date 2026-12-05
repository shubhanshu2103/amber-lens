"""HTML pages the demo video records besides the dashboard and the deck: the phone frame around the real capture page,
the real crate-label reader output, and source files with line numbers. Every value shown comes from the app or the repo."""

import base64
import html
import mimetypes
import re
from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

ROOT = Path(__file__).resolve().parents[2]
BASE = """<!doctype html><html><head><meta charset="utf-8"><style>
body { margin: 0; width: 1920px; height: 1080px; background: #EEF2F0; color: #1F2A2C; font: 26px "Segoe UI", sans-serif; }
.card { background: #FBFCFB; border-radius: 22px; padding: 26px 30px; box-shadow: 0 2px 14px rgba(30, 59, 63, .1); }
h2 { font: 600 30px "Segoe UI Semibold", "Segoe UI", sans-serif; margin: 0 0 16px; }
.note { color: #46565A; font-size: 22px; margin: 12px 0 0; }
.mono { font-family: "Cascadia Mono", Consolas, monospace; }
%s</style></head><body>%s</body></html>"""


def data_uri(path: Path) -> str:
    kind = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def capture_host(photo: Path, capture_url: str) -> str:
    css = """body { display: flex; gap: 64px; align-items: center; justify-content: center; }
#shot { width: 500px; opacity: .3; transition: opacity .6s; } #shot img { width: 100%; border-radius: 12px; display: block; }
.phone { background: #1E3B3F; border-radius: 46px; padding: 22px 14px; margin-top: -40px; }
iframe { width: 430px; height: 800px; border: 0; border-radius: 28px; background: #fff; display: block; }
#saved { width: 560px; } dl { margin: 0; display: grid; grid-template-columns: auto 1fr; gap: 16px 22px; font-size: 24px; }
dt { color: #46565A; } dd { margin: 0; font-weight: 600; }"""
    body = f"""<div class="card" id="shot"><h2>The photo</h2><img src="{data_uri(photo)}" alt="">
<p class="note">Real nameplate photo from the tuning set</p></div>
<div class="phone"><iframe src="{capture_url}" title="Capture page"></iframe></div>
<div class="card" id="saved"><h2>Saved on the laptop</h2><p id="wait" class="note">Waiting for the photo…</p><dl id="facts"></dl></div>"""
    return BASE % (css, body)


def crate_page(fixture: Path, output: dict) -> str:
    css = """body { display: flex; gap: 48px; align-items: flex-start; justify-content: center; padding-top: 110px; box-sizing: border-box; }
#label { width: 760px; } #label img { width: 100%; border: 1px solid #C8D3CF; border-radius: 8px; display: block; }
#label .note { word-break: break-all; } #out { width: 920px; } table { border-collapse: collapse; width: 100%; font-size: 22px; }
th { text-align: left; color: #46565A; font-weight: 600; padding: 10px 14px; border-bottom: 2px solid #C8D3CF; }
td { padding: 12px 14px; border-bottom: 1px solid #D6DFDB; vertical-align: top; }
.chip { color: #fff; font-weight: 700; padding: 3px 14px; border-radius: 999px; font-size: 20px; }
.read { background: #0E7A4F; } .disputed { background: #B93C0B; } .flag { color: #B93C0B; font-weight: 700; }"""
    rows = "".join(
        f"""<tr id="r-{f['name']}"><td class="mono">{f['name']}</td><td><span class="chip {f['status']}">{f['status'].upper()}</span></td>
<td class="mono">{html.escape(f['value'] or 'no value')}</td><td class="mono">{html.escape(f['ocr_value'] or '')}</td>
<td>{'<span class="flag">instruction, flagged</span>' if f['injection_flag'] else 'no'}</td></tr>""" for f in output["fields"])
    rel = fixture.relative_to(ROOT).as_posix()
    body = f"""<div class="card" id="label"><h2>Crate label</h2><img src="{data_uri(fixture)}" alt="">
<p class="note mono">{rel}</p></div>
<div class="card" id="out"><h2>Reader output on this label</h2><table><tr><th>Field</th><th>Status</th><th>Value</th>
<th>OCR text</th><th>Injection</th></tr>{rows}</table>
<p class="note">Real run of the crate-label reader, saved as JSON. Vision model {html.escape(output['model'])}, checked by local OCR.</p></div>"""
    return BASE % (css, body)


def find_line(path: Path, pattern: str, after: int = 1) -> int:
    """1-based number of the first line at or after `after` that matches `pattern`."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return next(i for i in range(after, len(lines) + 1) if re.search(pattern, lines[i - 1]))


def code_page(blocks: list[tuple[str, int, int]], strip: str = "") -> str:
    """Each block is (repo-relative file, first line, last line), shown with its real line numbers."""
    fmt = HtmlFormatter(linenos="inline", style="friendly", nobackground=True)
    css = fmt.get_style_defs(".code") + """
body { display: flex; flex-direction: column; gap: 22px; padding: 80px 140px 0; box-sizing: border-box; }
.code pre { font: 19px/1.36 "Cascadia Mono", Consolas, monospace; margin: 0; }
.code .linenos { color: #8A9A9D; padding-right: 18px; }
.file { font: 600 22px "Cascadia Mono", Consolas, monospace; color: #1E3B3F; margin: 0 0 10px; }
.strip { font-size: 24px; } .strip span { display: inline-block; margin: 6px 8px 0 0; padding: 4px 14px; border-radius: 999px;
  background: #1E3B3F; color: #F4F7F6; font-family: "Cascadia Mono", Consolas, monospace; font-size: 22px; }"""
    parts = [f'<div class="card strip" id="strip">{strip}</div>'] if strip else []
    for n, (rel, first, last) in enumerate(blocks):
        source = "\n".join((ROOT / rel).read_text(encoding="utf-8").splitlines()[first - 1:last])
        fmt = HtmlFormatter(linenos="inline", linenostart=first, cssclass="code", style="friendly", nobackground=True)
        parts.append(f'<div class="card" id="b{n}"><p class="file">{rel} · lines {first}-{last}</p>'
                     f"{highlight(source, PythonLexer(), fmt)}</div>")
    return BASE % (css, "".join(parts))
