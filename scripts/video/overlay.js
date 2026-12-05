// Demo-video overlay drawn above the real page: step label, caption, cursor, highlight, zoom and an inset card.
window.ov = (() => {
  const root = document.createElement("div");
  root.id = "ov-root";
  root.innerHTML = `<style>
#ov-root { position: fixed; inset: 0; pointer-events: none; z-index: 2147483647; font-family: "Segoe UI", system-ui, sans-serif; }
#ov-label { position: absolute; left: 50%; top: 18px; transform: translateX(-50%); background: #1E3B3F; color: #F4F7F6;
  font: 600 26px "Segoe UI", sans-serif; padding: 10px 28px; border-radius: 999px; box-shadow: 0 4px 18px rgba(0,0,0,.25); white-space: nowrap; }
#ov-label::before { content: ""; display: inline-block; width: 14px; height: 14px; border-radius: 50%; background: #F2A900;
  margin-right: 14px; vertical-align: middle; }
#ov-cap { position: absolute; left: 50%; bottom: 34px; transform: translateX(-50%); background: rgba(20,32,34,.92); color: #fff;
  font: 600 34px "Segoe UI", sans-serif; padding: 14px 38px; border-radius: 14px; white-space: nowrap; }
#ov-hl { position: absolute; border: 4px solid #F2A900; border-radius: 12px; box-shadow: 0 0 0 4000px rgba(15,25,27,.32);
  opacity: 0; transition: all .6s ease; }
#ov-cur { position: absolute; left: 0; top: 0; transition: transform 1.1s cubic-bezier(.45,.05,.35,1); }
#ov-cur svg { filter: drop-shadow(0 2px 3px rgba(0,0,0,.45)); }
#ov-ring { position: absolute; width: 60px; height: 60px; margin: -30px 0 0 -30px; border: 4px solid #F2A900; border-radius: 50%; opacity: 0; }
#ov-ring.on { animation: ov-ring .7s ease-out; }
@keyframes ov-ring { from { opacity: 1; transform: scale(.3); } to { opacity: 0; transform: scale(1.5); } }
#ov-inset { position: absolute; background: #FBFCFB; border-radius: 16px; box-shadow: 0 8px 40px rgba(0,0,0,.35); padding: 20px;
  font: 24px "Segoe UI", sans-serif; color: #1F2A2C; opacity: 0; transition: opacity .5s; }
</style><div id="ov-label"></div><div id="ov-hl"></div><div id="ov-inset"></div><div id="ov-ring"></div>
<div id="ov-cur"><svg width="40" height="40" viewBox="0 0 24 24"><path d="M4 2l15 11-6.5 1.2L16 21l-3 1.4-3.4-6.9L4 19z"
fill="#fff" stroke="#1F2A2C" stroke-width="1.4" stroke-linejoin="round"/></svg></div><div id="ov-cap"></div>`;
  document.documentElement.appendChild(root);
  const $ = (id) => root.querySelector(`#${id}`);
  let at = { x: 960, y: 640 };
  const box = (r, pad = 10) => ({ left: `${r.x - pad}px`, top: `${r.y - pad}px`, width: `${r.width + 2 * pad}px`, height: `${r.height + 2 * pad}px` });
  return {
    init(label, caption) {
      $("ov-label").textContent = label;
      $("ov-cap").textContent = caption;
      $("ov-cap").hidden = !caption;
      this.move(at.x, at.y);
    },
    move(x, y) {
      at = { x, y };
      $("ov-cur").style.transform = `translate(${x - 7}px, ${y - 5}px)`;
    },
    hl(r) {
      Object.assign($("ov-hl").style, r ? { ...box(r), opacity: 1 } : { opacity: 0 });
    },
    click() {
      const ring = $("ov-ring");
      Object.assign(ring.style, { left: `${at.x}px`, top: `${at.y}px` });
      ring.classList.remove("on");
      void ring.offsetWidth;
      ring.classList.add("on");
    },
    inset(html, r) {
      const el = $("ov-inset");
      if (html) el.innerHTML = html;
      Object.assign(el.style, r ? { left: `${r.x}px`, top: `${r.y}px`, width: `${r.width}px`, opacity: 1 } : { opacity: 0 });
    },
    zoom(selector, r, scale) {  // scale the element around the centre of rect r; scale 1 undoes it
      const el = document.querySelector(selector), base = el.getBoundingClientRect();
      el.style.transition = "transform .9s ease";
      el.style.transformOrigin = `${r.x + r.width / 2 - base.left}px ${r.y + r.height / 2 - base.top}px`;
      el.style.transform = scale === 1 ? "" : `scale(${scale})`;
    },
    lines(pre, first, last) {  // rect of source lines first..last in a Pygments block with inline line numbers
      const nums = [...document.querySelectorAll(`#${pre} .linenos`)].filter((n) => +n.textContent >= first && +n.textContent <= last);
      const block = document.querySelector(`#${pre} pre`).getBoundingClientRect();
      const a = nums[0].getBoundingClientRect(), b = nums[nums.length - 1].getBoundingClientRect();
      return { x: block.left + 8, y: a.top - 2, width: block.width - 16, height: b.bottom - a.top + 4 };
    },
  };
})();
