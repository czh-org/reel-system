// vox-engine.js — 浏览器端辅助库：读取主题令牌、白名单缓动、单调曲线、中英字体拆分、安全框取框。
(function () {
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const prog = (t, t0, t1) => clamp((t - t0) / (t1 - t0));

  function cubicBezier(p1x, p1y, p2x, p2y) {
    const cx = 3 * p1x;
    const bx = 3 * (p2x - p1x) - cx;
    const ax = 1 - cx - bx;
    const cy = 3 * p1y;
    const by = 3 * (p2y - p1y) - cy;
    const ay = 1 - cy - by;
    const fx = (u) => ((ax * u + bx) * u + cx) * u;
    const dx = (u) => (3 * ax * u + 2 * bx) * u + cx;
    const fy = (u) => ((ay * u + by) * u + cy) * u;
    return function (x) {
      x = clamp(x);
      if (x === 0 || x === 1) return x;
      let u = x;
      for (let i = 0; i < 8; i++) {
        const err = fx(u) - x;
        const slope = dx(u);
        if (Math.abs(err) < 1e-6 || Math.abs(slope) < 1e-6) break;
        u -= err / slope;
      }
      return fy(clamp(u));
    };
  }

  // 仅允许 specs/DESIGN.md 规定的四种白名单缓动。
  const EASINGS = {
    linear: (x) => clamp(x),
    easeOutCubic: cubicBezier(0.33, 1, 0.68, 1),
    easeInOutCubic: cubicBezier(0.65, 0, 0.35, 1),
    easeOutBack: cubicBezier(0.34, 1.56, 0.64, 1),
  };

  function hex2rgb(hex) {
    const clean = String(hex).replace("#", "");
    return [0, 2, 4].map((i) => parseInt(clean.slice(i, i + 2), 16));
  }

  function rgb2hex(rgb) {
    return (
      "#" +
      rgb
        .map((v) => Math.round(clamp(v, 0, 255)).toString(16).padStart(2, "0"))
        .join("")
    );
  }

  function mix(hexA, hexB, t) {
    const a = hex2rgb(hexA);
    const b = hex2rgb(hexB);
    return rgb2hex(a.map((v, i) => lerp(v, b[i], clamp(t))));
  }

  function rgba(hex, alpha) {
    const c = hex2rgb(hex);
    return `rgba(${c[0]},${c[1]},${c[2]},${alpha})`;
  }

  // Fritsch-Carlson 单调三次插值，用于平滑数据曲线。
  function monotone(pts) {
    const n = pts.length;
    const xs = pts.map((p) => p[0]);
    const ys = pts.map((p) => p[1]);
    const d = [];
    const m = [];
    for (let i = 0; i < n - 1; i++) {
      d[i] = (ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]);
    }
    m[0] = d[0];
    m[n - 1] = d[n - 2];
    for (let i = 1; i < n - 1; i++) {
      m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
    }
    for (let i = 0; i < n - 1; i++) {
      if (d[i] === 0) {
        m[i] = 0;
        m[i + 1] = 0;
        continue;
      }
      const a = m[i] / d[i];
      const b = m[i + 1] / d[i];
      const s = a * a + b * b;
      if (s > 9) {
        const t = 3 / Math.sqrt(s);
        m[i] = t * a * d[i];
        m[i + 1] = t * b * d[i];
      }
    }
    return function (x) {
      if (x <= xs[0]) return ys[0];
      if (x >= xs[n - 1]) return ys[n - 1];
      let i = 0;
      while (x > xs[i + 1]) i++;
      const h = xs[i + 1] - xs[i];
      const u = (x - xs[i]) / h;
      const h00 = 2 * u ** 3 - 3 * u * u + 1;
      const h10 = u ** 3 - 2 * u * u + u;
      const h01 = -2 * u ** 3 + 3 * u * u;
      const h11 = u ** 3 - u * u;
      return h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1];
    };
  }

  // 将数字和拉丁字母包裹到 .lat，走拉丁字体。
  function splitFonts(el) {
    const isSvg = el.namespaceURI === "http://www.w3.org/2000/svg";
    const walk = (node) => {
      [...node.childNodes].forEach((ch) => {
        if (ch.nodeType === 3) {
          const s = ch.textContent || "";
          if (!/[0-9A-Za-z:%.,\-+×/]/.test(s)) return;
          const frag = document.createDocumentFragment();
          let buf = "";
          let mode = null;
          const flush = () => {
            if (!buf) return;
            if (mode === "lat") {
              const sp = isSvg
                ? document.createElementNS("http://www.w3.org/2000/svg", "tspan")
                : document.createElement("span");
              sp.setAttribute("class", "lat");
              sp.textContent = buf;
              frag.appendChild(sp);
            } else {
              frag.appendChild(document.createTextNode(buf));
            }
            buf = "";
          };
          for (const c of s) {
            const m = /[0-9A-Za-z:%.,\-+×/]/.test(c) ? "lat" : "cjk";
            if (m !== mode) {
              flush();
              mode = m;
            }
            buf += c;
          }
          flush();
          ch.replaceWith(frag);
        } else if (
          ch.nodeType === 1 &&
          !ch.classList.contains("lat") &&
          ch.tagName !== "svg" &&
          ch.tagName !== "SVG"
        ) {
          walk(ch);
        }
      });
    };
    walk(el);
  }

  function qaBoxes() {
    const out = [];
    document.querySelectorAll(".qa").forEach((el) => {
      let op = 1;
      let n = el;
      while (n && n !== document.body) {
        op *= parseFloat(getComputedStyle(n).opacity || "1");
        n = n.parentElement;
      }
      if (op < 0.05) return;
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) return;
      out.push({
        id: el.dataset.qa || el.id || (typeof el.className === "string" ? el.className : "svg"),
        x0: r.left,
        y0: r.top,
        x1: r.right,
        y1: r.bottom,
      });
    });
    return out;
  }

  function screenText() {
    return (document.body.innerText || "").replace(/\s+/g, " ").trim();
  }

  function getSafe() {
    if (window.REEL_THEME?.safePx) {
      return window.REEL_THEME.safePx;
    }
    return { l: 65, r: 1015, t: 154, b: 1574 };
  }

  window.REEL = {
    clamp,
    lerp,
    prog,
    easings: EASINGS,
    easeOutCubic: EASINGS.easeOutCubic,
    easeInOutCubic: EASINGS.easeInOutCubic,
    easeOutBack: EASINGS.easeOutBack,
    hex2rgb,
    rgb2hex,
    mix,
    rgba,
    monotone,
    splitFonts,
    qaBoxes,
    screenText,
    getSafe,
  };
  window.clamp = clamp;
  window.lerp = lerp;
  window.prog = prog;
  window.easeOutCubic = EASINGS.easeOutCubic;
  window.easeInOutCubic = EASINGS.easeInOutCubic;
  window.easeOutBack = EASINGS.easeOutBack;
  window.mix = mix;
  window.rgba = rgba;
  window.monotone = monotone;
  window.splitFonts = splitFonts;
  window.qaBoxes = qaBoxes;
  window.screenText = screenText;
})();
