import { useEffect, useMemo, useRef, useState, type RefObject } from 'react';

interface Dimensions {
  width: number;
  height: number;
}

export function useDimensions(ref: RefObject<HTMLElement | SVGElement | null>): Dimensions {
  const [dimensions, setDimensions] = useState<Dimensions>({ width: 0, height: 0 });

  useEffect(() => {
    let timeoutId: ReturnType<typeof setTimeout>;

    const updateDimensions = () => {
      if (ref.current) {
        const { width, height } = ref.current.getBoundingClientRect();
        setDimensions({ width, height });
      }
    };

    const debouncedUpdateDimensions = () => {
      clearTimeout(timeoutId);
      timeoutId = setTimeout(updateDimensions, 250); // Wait 250ms after resize ends
    };

    // Initial measurement
    updateDimensions();

    window.addEventListener('resize', debouncedUpdateDimensions);

    return () => {
      window.removeEventListener('resize', debouncedUpdateDimensions);
      clearTimeout(timeoutId);
    };

  }, [ref]);

  return dimensions;
}

export function RideSection() {
  return (
    <section className="ride-section" aria-labelledby="ride-title">
      <div className="ride-stage">
        <h2 id="ride-title" className="ride-title">Хочешь, чтобы я тебя прокатил?</h2>
        <p className="ride-hint">листай вниз</p>
      </div>
    </section>
  );
}

function FlipText({ text }: { text: string }) {
  const ref = useRef<HTMLHeadingElement>(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const el = ref.current!;
    const io = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { setInView(true); io.disconnect(); }
    }, { threshold: 0.35 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return (
    <h2 ref={ref} className={`flip-text${inView ? ' is-inview' : ''}`}>
      <span className="sr-only">{text}</span>
      <span aria-hidden="true">
        {[...text].map((char, i) => (
          <span key={i} className="flip-piece" style={{ animationDelay: `${i * 45}ms` }}>{char === ' ' ? '\u00A0' : char}</span>
        ))}
      </span>
    </h2>
  );
}

// NOTE: a Discord webhook URL in client code is public — anyone can extract it from the bundle and spam the channel.
const DISCORD_WEBHOOK = 'https://discord.com/api/webhooks/1582122769267556428/NSZlw6k3z-_Xa8E9CkEUFIWYPtKAojuGiJOuQWbcJc_5FF7P0pMpFoPDJx31aUoJhEVX';

type Message = { id: number; text: string; photo: string | null; time: string };

function MessageComposer() {
  const [text, setText] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const preview = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const send = async () => {
    if ((!text.trim() && !file) || sending) return;
    setSending(true);
    setError('');
    try {
      const content = text.trim();
      const response = file
        ? await fetch(DISCORD_WEBHOOK, {
            method: 'POST',
            body: (() => { const form = new FormData(); form.append('payload_json', JSON.stringify(content ? { content } : {})); form.append('files[0]', file, file.name); return form; })(),
          })
        : await fetch(DISCORD_WEBHOOK, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content }),
          });
      if (!response.ok) throw new Error(String(response.status));
      setMessages(list => [...list, {
        id: Date.now(),
        text: content,
        photo: file ? URL.createObjectURL(file) : null,
        time: new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }),
      }]);
      setText('');
      setFile(null);
    } catch {
      setError('Не удалось отправить. Попробуй ещё раз.');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="msg-wrap">
      <div className="msg-card">
        <label className="sr-only" htmlFor="msg-text">Твоё сообщение</label>
        <textarea
          id="msg-text"
          className="msg-textarea"
          value={text}
          onChange={event => setText(event.target.value)}
          onKeyDown={event => { if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) send(); }}
          placeholder="дарова брат"
        />
        {preview && (
          <div className="msg-preview">
            <img src={preview} alt="Выбранное фото" />
            <button type="button" className="msg-remove" aria-label="Убрать фото" onClick={() => setFile(null)}>×</button>
          </div>
        )}
        <div className="msg-actions">
          <label className="msg-attach">
            <input
              className="msg-file"
              type="file"
              accept="image/*"
              aria-label="Прикрепить фото"
              onChange={event => { setFile(event.target.files?.[0] ?? null); event.target.value = ''; }}
            />
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="3" /><circle cx="9" cy="9" r="2" /><path d="m21 15-4.5-4.5L6 21" /></svg>
          </label>
          <button type="button" className="msg-send" disabled={sending || (!text.trim() && !file)} onClick={send}>{sending ? 'Отправка…' : 'Отправить'}</button>
        </div>
        {error && <p className="msg-error" role="alert">{error}</p>}
        {messages.length > 0 && (
          <ul className="msg-list" aria-live="polite">
            {messages.map(message => (
              <li key={message.id} className="msg-bubble">
                {message.photo && <img src={message.photo} alt="Отправленное фото" />}
                {message.text && <p>{message.text}</p>}
                <span className="msg-time">{message.time}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

export function WriteSection() {
  return (
    <section className="write-section">
      <div className="write-inner">
        <FlipText text="Напиши мне!" />
        <MessageComposer />
      </div>
    </section>
  );
}

// One continuous line, sticky in the viewport: starts under the first heading,
// loops around it, sweeps down, then rises to a tip just above "Напиши мне!"
// as that heading arrives at the centre. Coordinates are viewport fractions.
export function AfterPortal() {
  const wrapRef = useRef<HTMLDivElement>(null);
  const stickyRef = useRef<HTMLDivElement>(null);
  const pathRef = useRef<SVGPathElement>(null);
  const { width, height } = useDimensions(stickyRef);

  const d = useMemo(() => {
    if (!width || !height) return '';
    const pt = (x: number, y: number) => `${(x * width).toFixed(1)} ${(y * height).toFixed(1)}`;
    return [
      `M${pt(0.66, 0.4)}`,
      `C${pt(0.8, 0.3)} ${pt(0.92, 0.36)} ${pt(0.9, 0.48)}`,
      `C${pt(0.88, 0.6)} ${pt(0.7, 0.64)} ${pt(0.66, 0.74)}`,
      `C${pt(0.62, 0.84)} ${pt(0.78, 0.9)} ${pt(0.86, 0.99)}`,
      `C${pt(0.88, 0.7)} ${pt(0.66, 0.52)} ${pt(0.52, 0.4)}`,
    ].join('');
  }, [width, height]);

  useEffect(() => {
    const wrap = wrapRef.current!;
    const p = pathRef.current;
    if (!p || !width) return;
    const len = p.getTotalLength();
    p.style.strokeDasharray = String(len);
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0;
    const update = () => {
      raf = 0;
      if (reduced) { p.style.strokeDashoffset = '0'; return; }
      const total = wrap.offsetHeight - innerHeight;
      const progress = total > 0 ? Math.min(1, Math.max(0, -wrap.getBoundingClientRect().top / total)) : 0;
      // Finish drawing slightly before the page bottom, so the tip lands as the heading centres.
      const drawn = Math.min(1, progress / 0.92);
      p.style.strokeDashoffset = String(len * (1 - drawn));
    };
    const onScroll = () => { if (!raf) raf = requestAnimationFrame(update); };
    update();
    addEventListener('scroll', onScroll, { passive: true });
    addEventListener('resize', onScroll);
    return () => { cancelAnimationFrame(raf); removeEventListener('scroll', onScroll); removeEventListener('resize', onScroll); };
  }, [width, height]);

  return (
    <div className="after-portal" ref={wrapRef}>
      <div className="line-sticky" ref={stickyRef}>
        {width > 0 && (
          <svg viewBox={`0 0 ${width} ${height}`} aria-hidden="true">
            <path ref={pathRef} d={d} stroke="#C2F84F" strokeWidth="6" strokeLinecap="round" fill="none" />
          </svg>
        )}
      </div>
      <RideSection />
      <WriteSection />
    </div>
  );
}
