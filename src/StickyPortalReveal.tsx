"use client";

import { useEffect, useId, useRef, useState, type CSSProperties, type ReactNode } from 'react';

export type PortalPhoto = { src: string; alt: string };

type Props = {
  word: string;
  letter?: number;
  image?: PortalPhoto;
  background?: ReactNode;
  children?: ReactNode;
  length?: number;
  ground?: string;
  ink?: string;
  weight?: number;
  className?: string;
};

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
const smooth = (t: number) => t * t * (3 - 2 * t);

function resolveColour(value: string, within: HTMLElement, fallback: string) {
  const probe = document.createElement('span');
  probe.style.cssText = 'position:absolute;width:0;height:0;visibility:hidden';
  probe.style.color = fallback;
  probe.style.color = value;
  within.appendChild(probe);
  const css = getComputedStyle(probe).color;
  probe.remove();
  const c = document.createElement('canvas');
  c.width = c.height = 1;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.fillStyle = fallback;
  g.fillStyle = css;
  g.fillRect(0, 0, 1, 1);
  const [r, gr, b] = g.getImageData(0, 0, 1, 1).data;
  return `rgb(${r}, ${gr}, ${b})`;
}

type Mark = { font: string; size: number; x: number; y: number; cx: number; cy: number; hx: number; hy: number; ax: number; ay: number };

// Find the actual opening in the glyph, so switching fonts doesn't move the window out of the letter.
function counterOf(ch: string, family: string, weight: number) {
  const S = 300;
  const c = document.createElement('canvas');
  c.width = c.height = S * 2;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.font = `${weight} ${S}px ${family}`;
  g.fillText(ch, S * 0.5, S * 1.4);
  const { data } = g.getImageData(0, 0, S * 2, S * 2);
  const ink = (x: number, y: number) => data[(y * S * 2 + x) * 4 + 3] > 127;
  let [l, t, r, b] = [S * 2, S * 2, 0, 0];
  for (let y = 0; y < S * 2; y++)
    for (let x = 0; x < S * 2; x++)
      if (ink(x, y)) {
        l = Math.min(l, x);
        r = Math.max(r, x);
        t = Math.min(t, y);
        b = Math.max(b, y);
      }

  let sx = Math.round((l + r) / 2);
  const sy = Math.round((t + Math.min(b, S * 1.4)) / 2);
  while (sx < r && ink(sx, sy)) sx++;
  const seen = new Uint8Array(S * S * 4);
  const stack = [sx, sy];
  let [cl, ct, cr, cb] = [sx, sy, sx, sy];
  let open = false;
  while (stack.length) {
    const y = stack.pop()!;
    const x = stack.pop()!;
    if (x <= l || x >= r || y <= t || y >= b) {
      open = true;
      break;
    }
    const i = y * S * 2 + x;
    if (seen[i] || ink(x, y)) continue;
    seen[i] = 1;
    cl = Math.min(cl, x);
    cr = Math.max(cr, x);
    ct = Math.min(ct, y);
    cb = Math.max(cb, y);
    stack.push(x + 1, y, x - 1, y, x, y + 1, x, y - 1);
  }
  // shortcut: non-round glyphs get an approximate opening; pick a round letter for a clean zoom.
  if (open) [cl, ct, cr, cb] = [l + (r - l) * 0.3, t + (b - t) * 0.3, r - (r - l) * 0.3, b - (b - t) * 0.3];
  const f = (v: number, o: number) => (v - o) / S;
  return {
    ink: { l: f(l, S * 0.5), r: f(r, S * 0.5), t: f(t, S * 1.4), b: f(b, S * 1.4) },
    hole: { l: f(cl, S * 0.5), r: f(cr + 1, S * 0.5), t: f(ct, S * 1.4), b: f(cb + 1, S * 1.4) },
  };
}

export function StickyPortalReveal({
  word, letter, image, background, children, length = 2.5, ground = 'var(--background, #ecebe6)',
  ink = 'var(--foreground, #151515)', weight = 600, className = '',
}: Props) {
  const host = useRef<HTMLElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const photo = useRef<HTMLDivElement>(null);
  const title = useId();
  const [arrived, setArrived] = useState(false);
  const [reduced, setReduced] = useState(() => typeof window !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches);
  const letters = [...word];
  const pick = letter ?? Math.max(0, letters.findIndex((ch) => 'oOоО0'.includes(ch)));
  const prefix = letters.slice(0, pick).join('');
  const ch = letters[pick] ?? 'O';

  useEffect(() => {
    const preference = matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => setReduced(preference.matches);
    preference.addEventListener('change', update);
    return () => preference.removeEventListener('change', update);
  }, []);

  useEffect(() => {
    const el = host.current!;
    const cv = canvas.current!;
    const img = photo.current!;
    const g = cv.getContext('2d')!;
    let p = 0;
    let frame = 0;
    let running = false;
    let visible = false;
    let landed = false;
    let disposed = false;
    let then = performance.now();
    let mark: Mark | null = null;
    let size = { w: 0, h: 0, dpr: 1 };
    let drawn = '';
    let k = 0;
    let risen = getComputedStyle(cv).animationName === 'none';
    let colours = { ground: '#ecebe6', ink: '#151515' };

    const settle = () => {
      risen = true;
      drawn = '';
      draw(k);
    };
    const recolour = () => {
      colours = { ground: resolveColour(ground, el, '#ecebe6'), ink: resolveColour(ink, el, '#151515') };
      drawn = '';
      draw(k);
    };

    function measure() {
      const w = cv.clientWidth;
      const h = cv.clientHeight;
      if (disposed || !w || !h) return;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
      size = { w, h, dpr };
      const family = getComputedStyle(cv).fontFamily;
      g.font = `${weight} 100px ${family}`;
      g.letterSpacing = '-4px';
      const probe = g.measureText(word);
      const fit = Math.min(((w * (w < 640 ? 0.9 : 0.86)) / (probe.actualBoundingBoxRight + probe.actualBoundingBoxLeft)) * 100, h * 0.55);
      const font = `${weight} ${fit}px ${family}`;
      g.font = font;
      g.letterSpacing = `${-0.04 * fit}px`;
      const whole = g.measureText(word);
      const x = w / 2 - (whole.actualBoundingBoxRight - whole.actualBoundingBoxLeft) / 2;
      const y = h / 2 + (whole.actualBoundingBoxAscent - whole.actualBoundingBoxDescent) / 2;
      const lx = x + g.measureText(prefix).width;
      const { ink: box, hole } = counterOf(ch, family, weight);
      const ax = ((hole.r - hole.l) / 2) * fit;
      const ay = ((hole.b - hole.t) / 2) * fit;
      const cx = (hole.l + hole.r) / 2;
      const cy = (hole.t + hole.b) / 2;
      // Use the nearer edge so an off-center bowl cannot leak into the descender or the page.
      const hx = (ax + Math.min(cx - box.l, box.r - cx) * fit) / 2;
      const hy = (ay + Math.min(cy - box.t, box.b - cy) * fit) / 2;
      mark = { font, size: fit, x, y, cx: lx + cx * fit, cy: y + cy * fit, hx, hy, ax, ay };
      drawn = '';
      draw(k);
      wake();
    }

    function draw(k: number) {
      if (!mark || !size.w) return;
      const { w, h, dpr } = size;
      const key = `${k.toFixed(5)}|${w}|${h}|${colours.ground}|${colours.ink}`;
      if (key === drawn) return;
      drawn = key;
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, cv.width, cv.height);
      if (risen || k > 0) img.style.opacity = '1';
      if (k >= 1) return;

      const full = Math.hypot(w / 2 / (mark.ax * 0.96), h / 2 / (mark.ay * 0.96));
      const s = full ** (k * 0.7 + smooth(k) * 0.3);
      const m = smooth(clamp(k * 1.25, 0, 1));
      const tx = mark.cx + (w / 2 - mark.cx) * m;
      const ty = mark.cy + (h / 2 - mark.cy) * m;
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.globalCompositeOperation = 'source-over';
      g.fillStyle = colours.ground;
      g.fillRect(0, 0, w, h);
      g.setTransform(dpr * s, 0, 0, dpr * s, dpr * (tx - mark.cx * s), dpr * (ty - mark.cy * s));
      g.globalCompositeOperation = 'destination-out';
      g.beginPath();
      g.ellipse(mark.cx, mark.cy, mark.hx, mark.hy, 0, 0, Math.PI * 2);
      g.fill();
      g.globalCompositeOperation = 'source-over';
      g.font = mark.font;
      g.letterSpacing = `${-0.04 * mark.size}px`;
      g.fillStyle = colours.ink;
      g.fillText(word, mark.x, mark.y);
    }

    function wake() {
      if (running || !visible) return;
      running = true;
      then = performance.now();
      frame = requestAnimationFrame(tick);
    }

    function tick(now: number) {
      const dt = Math.min(0.05, (now - then) / 1000);
      then = now;
      const b = el.getBoundingClientRect();
      const target = clamp(-b.top / Math.max(1, b.height - size.h), 0, 1);
      p = reduced || Math.abs(target - p) > 0.5 ? target : p + (target - p) * (1 - Math.exp(-dt * 7));
      if (Math.abs(target - p) < 0.0002) p = target;
      k = reduced ? (p > 0.93 ? 1 : 0) : clamp(p / 0.86, 0, 1);
      draw(k);
      const e = k * 0.6 + smooth(k) * 0.4;
      img.style.transform = reduced ? 'none' : `translate3d(0, ${((1 - e) * size.h * 0.07).toFixed(1)}px, 0) scale(${(1.3 - 0.3 * e).toFixed(4)})`;
      if (!landed && p > 0.93) {
        landed = true;
        setArrived(true);
      } else if (landed && p < 0.88) {
        landed = false;
        setArrived(false);
      }
      running = visible && p !== target;
      if (running) frame = requestAnimationFrame(tick);
    }

    setArrived(false);
    cv.addEventListener('animationend', settle);
    const io = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      wake();
    });
    io.observe(el);
    const themed = new MutationObserver(recolour);
    themed.observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'style', 'data-theme'] });
    const scheme = matchMedia('(prefers-color-scheme: dark)');
    scheme.addEventListener('change', recolour);
    window.addEventListener('scroll', wake, { passive: true });
    const ro = new ResizeObserver(measure);
    ro.observe(cv);
    recolour();
    measure();
    void document.fonts.ready.then(measure);
    document.fonts.addEventListener('loadingdone', measure);

    return () => {
      disposed = true;
      cancelAnimationFrame(frame);
      window.removeEventListener('scroll', wake);
      io.disconnect();
      ro.disconnect();
      themed.disconnect();
      cv.removeEventListener('animationend', settle);
      scheme.removeEventListener('change', recolour);
      document.fonts.removeEventListener('loadingdone', measure);
    };
  }, [word, prefix, ch, ground, ink, weight, reduced]);

  const revealed = arrived;
  return (
    <section ref={host} aria-labelledby={title} className={`portal ${className}`} style={{ '--portal-height': `${(length + 1) * 100}svh`, background: ground, color: ink } as CSSProperties}>
      <div className="portal__pin">
        <div ref={photo} className="portal__photo">
          {background ?? (image && <img src={image.src} alt={image.alt} fetchPriority="high" />)}
        </div>
        <canvas ref={canvas} aria-hidden="true" className="portal__surface logo-rise" />
        <h1 id={title} className="sr-only">{word}</h1>
        <div data-arrived={revealed} inert={!revealed} className="logo-outro">
          {revealed && children}
        </div>
      </div>
    </section>
  );
}

export default StickyPortalReveal;
