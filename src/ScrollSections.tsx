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
    <div className="write-inner">
      <FlipText text="Напиши мне!" />
      <MessageComposer />
    </div>
  );
}

// Faithful port of the reference (Skiper19): 350svh section, heading at the top in normal flow,
// the long stroke anchored to the heading (right:-40%, overflow visible) drawing from
// pathLength 0.5->1 over the section scroll, then the next text block 200svh below.
const LINE_PATH =
  'M876.605 394.131C788.982 335.917 696.198 358.139 691.836 416.303C685.453 501.424 853.722 498.43 941.95 409.714C1016.1 335.156 1008.64 186.907 906.167 142.846C807.014 100.212 712.699 198.494 789.049 245.127C889.053 306.207 986.062 116.979 840.548 43.3233C743.932 -5.58141 678.027 57.1682 672.279 112.188C666.53 167.208 712.538 172.943 736.353 163.088C760.167 153.234 764.14 120.924 746.651 93.3868C717.461 47.4252 638.894 77.8642 601.018 116.979C568.164 150.908 557 201.079 576.467 246.924C593.342 286.664 630.24 310.55 671.68 302.614C756.114 286.446 729.747 206.546 681.86 186.442C630.54 164.898 492 209.318 495.026 287.644C496.837 334.494 518.402 366.466 582.455 367.287C680.013 368.538 771.538 299.456 898.634 292.434C1007.02 286.446 1192.67 309.384 1242.36 382.258C1266.99 418.39 1273.65 443.108 1247.75 474.477C1217.32 511.33 1149.4 511.259 1096.84 466.093C1044.29 420.928 1029.14 380.576 1033.97 324.172C1038.31 273.428 1069.55 228.986 1117.2 216.384C1152.2 207.128 1188.29 213.629 1194.45 245.127C1201.49 281.062 1132.22 280.104 1100.44 272.673C1065.32 264.464 1044.22 234.837 1032.77 201.413C1019.29 162.061 1029.71 131.126 1056.44 100.965C1086.19 67.4032 1143.96 54.5526 1175.78 86.1513C1207.02 117.17 1186.81 143.379 1156.22 166.691C1112.57 199.959 1052.57 186.238 999.784 155.164C957.312 130.164 899.171 63.7054 931.284 26.3214C952.068 2.12513 996.288 3.87363 1007.22 43.58C1018.15 83.2749 1003.56 122.644 975.969 163.376C948.377 204.107 907.272 255.122 913.558 321.045C919.727 385.734 990.968 497.068 1063.84 503.35C1111.46 507.456 1166.79 511.984 1175.68 464.527C1191.52 379.956 1101.26 334.985 1030.29 377.017C971.109 412.064 956.297 483.647 953.797 561.655C947.587 755.413 1197.56 941.828 936.039 1140.66C745.771 1285.32 321.926 950.737 134.536 1202.19C-6.68295 1391.68 -53.4837 1655.38 131.935 1760.5C478.381 1956.91 1124.19 1515 1201.28 1997.83C1273.66 2451.23 100.805 1864.7 303.794 2668.89';

export function AfterPortal() {
  const sectionRef = useRef<HTMLElement>(null);
  const pathRef = useRef<SVGPathElement>(null);

  useEffect(() => {
    const section = sectionRef.current!;
    const p = pathRef.current!;
    const len = p.getTotalLength();
    p.style.strokeDasharray = String(len);
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0;
    const update = () => {
      raf = 0;
      const total = section.offsetHeight - innerHeight;
      const progress = total > 0 ? Math.min(1, Math.max(0, -section.getBoundingClientRect().top / total)) : 0;
      const drawn = reduced ? 1 : 0.5 + 0.5 * progress;
      p.style.strokeDashoffset = String(len * (1 - drawn));
    };
    const onScroll = () => { if (!raf) raf = requestAnimationFrame(update); };
    update();
    addEventListener('scroll', onScroll, { passive: true });
    addEventListener('resize', onScroll);
    return () => { cancelAnimationFrame(raf); removeEventListener('scroll', onScroll); removeEventListener('resize', onScroll); };
  }, []);

  return (
    <section ref={sectionRef} className="ride-section" aria-labelledby="ride-title">
      <div className="ride-head">
        <h2 id="ride-title" className="ride-title">Хочешь, чтобы я тебя прокатил?</h2>
        <p className="ride-hint">листай вниз</p>
        <svg className="ride-line" viewBox="0 0 1278 2319" fill="none" aria-hidden="true">
          <path ref={pathRef} d={LINE_PATH} stroke="#C2F84F" strokeWidth="20" strokeLinecap="round" />
        </svg>
      </div>
      <div className="write-block">
        <WriteSection />
      </div>
    </section>
  );
}
