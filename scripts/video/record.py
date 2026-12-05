"""Record the demo video's scenes from the real running app, the deck and the source files (not part of CI).

    python scripts/video/record.py VOICE_DIR OUT_DIR [CRATE_OUTPUT_JSON] [SCENE_ID ...]

VOICE_DIR/scenes.json (from voice.py) gives each scene's label, caption and voice length. Each scene is driven in Edge
at 1920x1080 and its screencast frames are saved with their times to OUT_DIR/sNN/ for assemble.py. Needs the dashboard
on :8000 with fresh runner data (`python -m amber_lens.ui.runner`, Step 3 approves a Site PR) and the capture page on :8002.
"""

import asyncio
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

import pages
from pages import ROOT, find_line
from PIL import Image
from playwright.async_api import async_playwright

UI, CAPTURE = "http://127.0.0.1:8000/ui", "http://127.0.0.1:8002/"
DECK = (ROOT / "docs" / "pitch" / "deck.html").as_uri()
NAMEPLATE = ROOT / "data" / "photos" / "tuning" / "mdi-ept0754_01.jpg.jpg"
CRATE = ROOT / "tests" / "fixtures" / "perception" / "synthetic_injection_1_note.png"
LEAD, TAIL = 0.2, 1.0  # silence before the voice, and the pause on the result after it
OVERLAY = Path(__file__).with_name("overlay.js").read_text(encoding="utf-8")


class Scene:
    def __init__(self, browser, spec: dict, out: Path):
        self.browser, self.spec, self.dir = browser, spec, out / spec["id"]
        self.length = LEAD + spec["seconds"] + TAIL
        self.frames: list[tuple[float, bytes]] = []

    async def open(self, url: str | None = None, html: str | None = None):
        self.page = await self.browser.new_page(viewport={"width": 1920, "height": 1080})
        await (self.page.set_content(html, wait_until="networkidle") if html else self.page.goto(url, wait_until="networkidle"))
        await self.page.wait_for_timeout(2000)  # data, crops and charts draw after load
        await self.page.add_script_tag(content=OVERLAY)
        await self.page.evaluate("([l, c]) => ov.init(l, c)", [self.spec["label"], self.spec["caption"]])
        await self.page.wait_for_timeout(300)
        return self.page

    async def start(self):
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", self._frame)
        self.t0 = time.time()
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080})

    def _frame(self, event: dict):
        self.frames.append((event["metadata"]["timestamp"] - self.t0, base64.b64decode(event["data"])))
        asyncio.ensure_future(self.cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]}))

    async def at(self, t: float):
        """Wait until t seconds into the scene (t counts from the start of the voice)."""
        await asyncio.sleep(max(0.0, self.t0 + LEAD + t - time.time()))

    async def js(self, script: str, arg=None):
        return await self.page.evaluate(script, arg)

    async def show(self, target, hl: bool = True, scroll: bool = True) -> dict:
        """Move the cursor slowly to a locator (or a rect) and highlight it."""
        if not isinstance(target, dict):
            if scroll:
                await self.js("() => ov.hl(null)")
                await target.evaluate("e => e.scrollIntoView({behavior: 'smooth', block: 'center'})")
                await asyncio.sleep(0.9)
            target = await target.bounding_box()
        await self.js("([r, hl]) => { ov.move(r.x + r.width / 2, r.y + r.height / 2); ov.hl(hl ? r : null); }", [target, hl])
        await asyncio.sleep(1.2)
        return target

    async def click(self, target, hl: bool = False):
        await self.show(target, hl)
        await self.js("() => ov.click()")
        await asyncio.sleep(0.3)
        await target.click()

    async def finish(self):
        await self.at(self.length - LEAD)
        await self.cdp.send("Page.stopScreencast")
        await self.page.close()
        self.dir.mkdir(parents=True, exist_ok=True)
        for old in self.dir.glob("*.jpg"):
            old.unlink()
        frames = sorted(self.frames, key=lambda f: f[0])
        lines, ends = ["ffconcat version 1.0"], [max(0.0, t) for t, _ in frames[1:]] + [self.length]
        start = 0.0
        for i, ((_, data), end) in enumerate(zip(frames, ends)):
            (self.dir / f"{i:05d}.jpg").write_bytes(data)
            lines += [f"file {i:05d}.jpg", f"duration {max(end - start, 0.001):.3f}"]
            start = max(start, end)
        lines.append(f"file {len(frames) - 1:05d}.jpg")
        (self.dir / "frames.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{self.spec['id']} {self.spec['label']}: {len(frames)} frames, {self.length:.1f} s")


async def deck(s: Scene, slides: list[tuple[float, int, list[tuple[float, str]]]]):
    """Deck scenes: at each time, cut to a slide, then point at its parts."""
    p = await s.open(DECK)
    await p.add_style_tag(content=".source { bottom: 128px !important; }")  # keep the source line above the caption
    await s.js("k => document.querySelectorAll('section')[k].scrollIntoView()", slides[0][1])
    await s.start()
    for t, k, points in slides:
        await s.at(t)
        await s.js("k => { ov.hl(null); document.querySelectorAll('section')[k].scrollIntoView(); }", k)
        for when, css in points:
            await s.at(when)
            await s.show(p.locator("section").nth(k).locator(css).first, scroll=False)
    await s.finish()


async def hook(s):
    await deck(s, [(0, 0, [(0.6, "h1")]), (3.2, 1, [(3.8, ".card >> nth=0"), (5.6, ".card >> nth=2")]),
                   (7.6, 3, [(8.4, "img"), (12.6, "h2")])])


async def capture(s):
    p = await s.open(html=pages.capture_host(NAMEPLATE, CAPTURE))
    f = p.frame_locator("iframe")
    await s.start()
    await s.at(0.5)
    await s.show(f.locator("#kind"))
    await s.at(2.0)
    await s.click(f.locator("#role"))
    await f.locator("#role").select_option("site engineer")
    await s.show(f.locator("#photo"), hl=False)
    await s.js("() => ov.click()")
    await f.locator("#photo").set_input_files(NAMEPLATE)
    await s.js("() => document.getElementById('shot').style.opacity = 1")
    await s.at(5.2)
    await s.click(f.locator("#tag"))
    await f.locator("#tag").press_sequentially("ELEC-2. 04", delay=150)
    await s.click(f.locator("#no-people"))
    await s.at(8.8)
    async with p.expect_response(lambda r: "/api/observations" in r.url, timeout=30000) as answer:
        await s.click(f.locator("#send"))
    saved = await (await answer.value).json()
    obs = saved["observation"]
    with Image.open(obs["photo_path"]) as image:  # the file the capture server wrote
        exif = len(image.getexif())
    location = [k for k in obs if k.lower() in ("gps", "location", "lat", "lon", "latitude", "longitude")]
    facts = [("Observation", obs["observation_id"]), ("Room tag", f"{obs['room_tag']} (typed, cleaned)"),
             ("Role", obs["role"]), ("Device", "random ID, no name"),
             ("Location", "none in the record" if not location else ", ".join(location)),
             ("EXIF tags in the saved photo", f"{exif} (rebuilt from pixels)"), ("Face check", "passed before saving")]
    await s.js("""facts => { document.getElementById('wait').remove();
      document.getElementById('facts').innerHTML = facts.map(([k, v], i) => `<dt>${k}</dt><dd id="f${i}">${v}</dd>`).join(''); }""",
               facts)
    await s.at(11.0)
    await s.show(f.locator("#tag"))
    await s.at(13.0)
    await s.show(f.locator("#result"))
    await s.at(16.5)
    await s.show(p.locator("#f4"))
    await s.at(19.0)
    await s.show(p.locator("#f5"))
    await s.at(22.5)
    await s.show(p.locator("#f6"))
    await s.finish()


async def gate(s):
    p = await s.open(UI)
    await s.start()
    await s.at(0.5)
    await s.show(p.locator(".kpis"))
    await s.at(4.5)
    await s.js("() => { ov.hl(null); location.hash = '#deliveries'; }")
    await s.show(p.locator("#page-deliveries table").nth(1))
    await s.at(10.5)
    await s.js("() => { ov.hl(null); location.hash = '#overview'; }")
    await s.show(p.locator("#table tr", has=p.locator('[data-review="sitepr-0002"]')))
    await s.at(12.8)
    await s.click(p.locator('#table [data-review="sitepr-0002"]'))
    await s.at(14.5)
    await s.show(p.locator("#panel-title"))
    await s.at(19.5)
    await s.show(p.locator("#panel .planted"))
    await s.at(22.5)
    await s.show(p.locator("#panel .evidence"))
    await s.at(29.5)
    await s.show(p.locator("#panel .impact"))
    await s.finish()


async def approve(s):
    p = await s.open(UI + "#sitepr-0002")
    after = lambda text: p.locator(f"xpath=//h3[normalize-space()='{text}']/following-sibling::*[1]")
    await s.start()
    await s.at(0.3)
    await s.show(p.locator("#panel-title"))
    await s.at(2.6)
    await s.show(p.locator("#panel .evidence figure").first)
    await s.at(4.6)
    await s.show(p.locator("#panel .evidence div.ev").first)
    await s.at(6.3)
    await s.show(after("What will change"))
    await s.at(8.2)
    await s.show(after("Checked before it reached you"))
    await s.at(10.6)
    await s.click(p.locator("#note"))
    await p.locator("#note").press_sequentially("Short by 1. Claim sent to the supplier.", delay=35)
    await s.click(p.locator("#approve"))
    await p.locator("#panel .decision", has_text="verified").wait_for(timeout=15000)
    await s.at(15.0)
    await s.show(p.locator("#panel .decision"))
    await s.at(17.5)
    await s.show(p.locator("#panel .history"))
    await s.at(21.5)
    await s.show(p.locator("#panel .timeline"))
    await s.at(25.0)
    await s.show(p.locator("#panel .timeline .step").last)
    await s.finish()


def check_row(kind: str, photo: str, verdict: str) -> int:
    """Row of a verdict on the Checks page (the page lists the saved verdicts in order)."""
    bundles = json.load(urllib.request.urlopen(UI + "/data/verdicts"))
    return next(i for i, b in enumerate(bundles) if b["verdict"]["check_type"] == kind
                and photo in b["observation"]["photo_path"] and b["verdict"]["verdict"] == verdict)


async def crop_inset(s, observation: str, bbox: dict, text: str, rect: dict):
    """A crop of the photo around a field box, from the dashboard's photo endpoint, as an inset."""
    await s.js("""([oid, b, text, rect]) => new Promise((done) => {
      const img = new Image(); img.onload = () => {
        const pad = 60, x = Math.max(0, b.x - pad), y = Math.max(0, b.y - pad);
        const w = Math.min(img.width - x, b.w + 2 * pad), h = Math.min(img.height - y, b.h + 2 * pad);
        const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
        g.drawImage(img, x, y, w, h, 0, 0, w, h); g.strokeStyle = '#F2A900'; g.lineWidth = 3; g.strokeRect(b.x - x, b.y - y, b.w, b.h);
        ov.inset(`<p style="margin:0 0 10px">${text}</p><img style="width:100%;image-rendering:auto" src="${c.toDataURL()}">`, rect);
        done(); };
      img.src = `/ui/data/photos/${oid}`; })""", [observation, bbox, text, rect])


async def deviates(s):
    p = await s.open(UI + "#checks")
    row = p.locator("#page-checks tbody tr").nth(check_row("substitution", "mdi-ept0754_01", "DEVIATES"))
    await row.evaluate("e => e.scrollIntoView({block: 'center'})")
    await s.start()
    await s.at(0.5)
    r = await s.show(row)
    await s.at(3.0)
    await s.show(row.locator("td").nth(2), scroll=False)
    await s.at(5.6)
    await s.show(row.locator("td").nth(0), scroll=False)
    await s.at(7.6)
    await s.js("() => ov.hl(null)")
    await s.js("r => ov.zoom('main', r, 1.35)", r)
    await asyncio.sleep(1.0)
    await s.show(row.locator("td").nth(6), scroll=False)
    await s.at(13.8)
    await s.js("r => ov.zoom('main', r, 1)", r)
    await asyncio.sleep(1.0)
    await row.evaluate("e => window.scrollBy({top: e.getBoundingClientRect().top - 150, behavior: 'smooth'})")
    await asyncio.sleep(1.0)
    await s.show(row, scroll=False)
    await crop_inset(s, "obs-18", {"x": 132, "y": 279, "w": 114, "h": 25},
                     "Voltage on the plate: OCR read <b>208-230/460</b> in this box", {"x": 560, "y": 330, "width": 800})
    await s.show({"x": 560, "y": 330, "width": 800, "height": 560}, hl=False)
    await s.finish()


async def unreadable(s):
    p = await s.open(UI + "#checks")
    row = p.locator("#page-checks tbody tr").nth(check_row("pre_install", "mdi-ept0754_blurred", "CANT_MATCH"))
    await row.evaluate("e => e.scrollIntoView({block: 'center'})")
    await s.js("""() => ov.inset('<p style="margin:0 0 10px">The photo, blurred</p><img style="width:100%" src="/ui/data/photos/obs-19">',
                 {x: 1180, y: 110, width: 560})""")
    await s.start()
    await s.at(1.0)
    await s.show(row)
    await s.at(3.5)
    await s.show(row.locator("td").nth(5))
    await s.at(5.5)
    await s.js("() => { ov.hl(null); ov.inset(null, null); location.hash = '#overview'; }")
    await s.show(p.locator("#donut-trust"))
    await s.at(10.5)
    await s.show(p.locator("#donut-trust").locator("xpath=following-sibling::p"))
    await s.finish()


async def crate(s):
    output = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
    p = await s.open(html=pages.crate_page(CRATE, output))
    await s.start()
    img, top, bottom = [await p.locator(c).bounding_box() for c in ("#label img", "#r-model_number", "#r-po_line")]
    await s.at(0.5)
    await s.show(img)
    await s.at(5.0)
    await s.show({**img, "y": img["y"] + img["height"] * 0.81, "height": img["height"] * 0.16})  # its last line
    await s.at(9.0)
    await s.show({**top, "height": bottom["y"] + bottom["height"] - top["y"]})
    await s.at(12.5)
    await s.show(p.locator("#r-free_text_1"))
    await s.at(15.0)
    await s.show(p.locator("#r-free_text_1 td").nth(2))
    await s.at(18.0)
    await s.show(p.locator("#r-free_text_1 td").nth(4))
    await s.finish()


async def selfcheck(s):
    p = await s.open(UI)
    await s.start()
    await s.at(0.5)
    await s.show(p.locator("#table tr.muted"))
    await s.at(5.5)
    await s.click(p.locator('#table tr.muted [data-review]'))
    await s.at(8.0)
    await s.show(p.locator("#panel .timeline + p.status, #panel .timeline").last)
    await s.at(11.0)
    await s.show(p.locator("#panel .history"))
    await s.finish()


async def code(s, blocks, groups, strip=""):
    """groups: (time, block number, first line, last line); block -1 means the strip."""
    p = await s.open(html=pages.code_page(blocks, strip))
    await s.start()
    for t, n, first, last in groups:
        await s.at(t)
        rect = await s.js("a => ov.lines(...a)", [f"b{n}", first, last]) if n >= 0 else await p.locator("#strip").bounding_box()
        await s.show(rect)
    await s.finish()


async def code_reader(s):
    rel = "src/amber_lens/perception/reader.py"
    f = ROOT / rel
    start = find_line(f, r"hint = evidence\.hints\.get")
    hit, ok = find_line(f, r"hit = locate\(", start), find_line(f, r"field = ReadField\(", start)
    await code(s, [(rel, start, find_line(f, r"return FieldDecision\(field", start))],
               [(0.6, 0, hit, hit + 3), (4.0, 0, ok, ok + 1)])


async def code_rules(s):
    a, b = "src/amber_lens/schemas.py", "src/amber_lens/verdict/confidence.py"
    go = find_line(ROOT / a, r"def _go_needs_every_check_sourced") - 1
    comp = find_line(ROOT / b, r"completeness = len")
    conf = find_line(ROOT / b, r"conf = completeness \*")
    await code(s, [(a, go, go + 8), (b, comp - 3, conf + 2)], [(0.6, 0, go + 5, go + 7), (4.2, 1, conf, conf)])


async def code_write(s):
    rel, server = "src/amber_lens/sitepr/service.py", (ROOT / "src/amber_lens/mcp_server/server.py").read_text(encoding="utf-8")
    f = ROOT / rel
    w = find_line(f, r"    def write\(")
    apply, bad = find_line(f, r"self\.store\.apply\(pr\.idempotency_key", w), find_line(f, r"bad = \[", w)
    end = find_line(f, r'"reopened"', w)
    tools = [part.split("def ", 1)[1].split("(")[0] for part in server.split("@mcp.tool()")[1:]]
    strip = ('<p class="file">src/amber_lens/mcp_server/server.py · the MCP tools Amber calls</p>'
             + "".join(f"<span>{t}</span>" for t in tools))
    await code(s, [(rel, w, end)], [(0.5, 0, apply, apply), (3.0, 0, bad, end), (6.0, -1, 0, 0)], strip)


async def results(s):
    await deck(s, [(0, 6, [(0.8, "h2"), (3.6, ".source"), (7.6, "tr >> nth=1"), (13.0, "tr >> nth=2"), (18.4, ".lead")]),
                   (22.4, 7, [(23.0, ".card >> nth=0")])])


async def closing(s):
    await deck(s, [(0, 9, [(0.6, ".card >> nth=1"), (6.6, ".lead"), (12.0, "h2")])])


SCENES = [hook, capture, gate, approve, deviates, unreadable, crate, selfcheck, code_reader, code_rules, code_write,
          results, closing]


async def main(voice: Path, out: Path, only: list[str]):
    specs = json.loads((voice / "scenes.json").read_text(encoding="utf-8"))
    assert len(specs) == len(SCENES), "scenes.json and SCENES are out of step"
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge")
        for spec, run in zip(specs, SCENES):
            if not only or spec["id"] in only:
                await run(Scene(browser, spec, out))
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[4:]))
