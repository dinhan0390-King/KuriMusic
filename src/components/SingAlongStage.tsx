import React, { useCallback, useEffect, useRef, useState } from 'react';
import type { CursorMode, LyricLine } from '../types/song';
import { CursorGlyph } from './CursorIcon';

interface SingAlongStageProps {
  videoRef: React.RefObject<HTMLVideoElement | null>;
  lines: LyricLine[];
  cursorMode: CursorMode;
  overlayMode?: boolean;
  chromeVisible?: boolean;
}

interface WordRect {
  cx: number;
  top: number;
  width: number;
}

interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
  r: number;
  life: number;
  maxLife: number;
  alpha: number;
  color: string;
}

function clamp(v: number, lo: number, hi: number): number {
  return v < lo ? lo : v > hi ? hi : v;
}

function findLineIndexAtTime(lines: LyricLine[], t: number): number {
  if (lines.length === 0) return -1;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    // Show line slightly early (0.45s lead-in) and hold until next line starts (up to +0.8s)
    const nextStart = i + 1 < lines.length ? lines[i + 1].start : line.end + 1.5;
    const holdEnd = Math.min(nextStart - 0.12, line.end + 0.9);
    if (t >= line.start - 0.48 && t <= holdEnd) {
      return i;
    }
  }
  return -1;
}

function findUpcomingLineIndex(lines: LyricLine[], t: number): number {
  for (let i = 0; i < lines.length; i++) {
    if (lines[i].start > t) return i;
  }
  return -1;
}

export const SingAlongStage: React.FC<SingAlongStageProps> = ({
  videoRef,
  lines,
  cursorMode,
  overlayMode = false,
  chromeVisible = true,
}) => {
  const stageRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const cursorOuterRef = useRef<HTMLDivElement>(null);
  const cursorInnerRef = useRef<HTMLDivElement>(null);
  const wordRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const wordRectsRef = useRef<WordRect[]>([]);
  const particlesRef = useRef<Particle[]>([]);
  const lastWordIndexRef = useRef<number>(-1);
  const lastTrailTimeRef = useRef<number>(0);
  const activeLineIdxRef = useRef<number>(-1);
  const cursorModeRef = useRef<CursorMode>(cursorMode);

  const [activeLineIdx, setActiveLineIdx] = useState<number>(() =>
    lines.length > 0 ? 0 : -1,
  );
  const [nextLineIdx, setNextLineIdx] = useState<number>(() =>
    lines.length > 1 ? 1 : -1,
  );
  const [isInterlude, setIsInterlude] = useState<boolean>(true);

  cursorModeRef.current = cursorMode;

  const measureWords = useCallback(() => {
    const stage = stageRef.current;
    if (!stage) return;
    const stageBox = stage.getBoundingClientRect();
    const rects: WordRect[] = [];
    for (let i = 0; i < wordRefs.current.length; i++) {
      const el = wordRefs.current[i];
      if (!el) continue;
      const r = el.getBoundingClientRect();
      rects.push({
        cx: r.left - stageBox.left + r.width / 2,
        top: r.top - stageBox.top,
        width: r.width,
      });
    }
    wordRectsRef.current = rects;
  }, []);

  const spawnLandingBurst = useCallback((x: number, y: number, mode: CursorMode) => {
    const count = mode === 'steam' ? 6 : mode === 'star' ? 5 : 4;
    for (let i = 0; i < count; i++) {
      const spread = (i / Math.max(1, count - 1) - 0.5) * 2;
      const speed = 18 + Math.random() * 28;
      particlesRef.current.push({
        x: x + spread * 8,
        y: y - 2,
        vx: spread * speed * 1.15,
        vy: -14 - Math.random() * 26,
        r: mode === 'steam' ? 4 + Math.random() * 5.5 : 3 + Math.random() * 3.5,
        life: 0,
        maxLife: mode === 'steam' ? 0.58 + Math.random() * 0.25 : 0.42 + Math.random() * 0.18,
        alpha: mode === 'steam' ? 0.78 : 0.85,
        color:
          mode === 'star'
            ? i % 2 === 0
              ? '#ffe066'
              : '#ffffff'
            : '#f8fbff',
      });
    }
  }, []);

  const spawnTrailWisp = useCallback((x: number, y: number, mode: CursorMode) => {
    if (mode === 'stone') {
      particlesRef.current.push({
        x: x + (Math.random() - 0.5) * 4,
        y: y - 4,
        vx: -8 + Math.random() * 16,
        vy: -4 - Math.random() * 10,
        r: 2.5 + Math.random() * 2.5,
        life: 0,
        maxLife: 0.32,
        alpha: 0.45,
        color: '#e2e8f0',
      });
      return;
    }
    particlesRef.current.push({
      x: x + (Math.random() - 0.5) * 10,
      y: y - 8 + (Math.random() - 0.5) * 6,
      vx: -10 + Math.random() * 20,
      vy: -18 - Math.random() * 18,
      r: mode === 'steam' ? 3.5 + Math.random() * 5 : 2.5 + Math.random() * 3,
      life: 0,
      maxLife: mode === 'steam' ? 0.48 + Math.random() * 0.2 : 0.35,
      alpha: mode === 'steam' ? 0.55 : 0.75,
      color: mode === 'star' ? '#fff3a1' : '#ffffff',
    });
  }, []);

  // Re-measure words whenever active line changes, window resizes, or fonts finish loading
  useEffect(() => {
    activeLineIdxRef.current = activeLineIdx;
    lastWordIndexRef.current = -1;
    wordRefs.current = wordRefs.current.slice(0, activeLineIdx >= 0 ? lines[activeLineIdx]?.words.length ?? 0 : 0);

    const rafId = requestAnimationFrame(measureWords);
    const stage = stageRef.current;
    let ro: ResizeObserver | null = null;
    if (stage && typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver(() => measureWords());
      ro.observe(stage);
    }
    document.fonts?.ready.then(() => measureWords());

    return () => {
      cancelAnimationFrame(rafId);
      ro?.disconnect();
    };
  }, [activeLineIdx, lines, overlayMode, chromeVisible, measureWords]);

  // Size particle canvas sharply with DPR
  useEffect(() => {
    const syncCanvasSize = () => {
      const stage = stageRef.current;
      const canvas = canvasRef.current;
      if (!stage || !canvas) return;
      const rect = stage.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      const ctx = canvas.getContext('2d');
      if (ctx) {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
    };
    syncCanvasSize();
    const stage = stageRef.current;
    let ro: ResizeObserver | null = null;
    if (stage && typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver(syncCanvasSize);
      ro.observe(stage);
    }
    return () => ro?.disconnect();
  }, []);

  // Main 60fps requestAnimationFrame loop (reads video.currentTime directly, zero per-frame React re-renders!)
  useEffect(() => {
    let rafId = 0;
    let prevTs = performance.now();

    const tick = (now: number) => {
      const dt = Math.min(0.05, Math.max(0.001, (now - prevTs) / 1000));
      prevTs = now;

      const video = videoRef.current;
      const t = video ? video.currentTime : 0;
      const isPlaying = video ? !video.paused && !video.ended : false;

      // Determine active line index (only update React state when line actually switches)
      const foundLineIdx = findLineIndexAtTime(lines, t);
      if (foundLineIdx !== activeLineIdxRef.current) {
        activeLineIdxRef.current = foundLineIdx;
        setActiveLineIdx(foundLineIdx);
        setIsInterlude(foundLineIdx === -1);
        const upcoming = findUpcomingLineIndex(lines, t);
        setNextLineIdx(foundLineIdx >= 0 ? (foundLineIdx + 1 < lines.length ? foundLineIdx + 1 : -1) : upcoming);
      } else if (foundLineIdx === -1) {
        const upcoming = findUpcomingLineIndex(lines, t);
        setNextLineIdx((prev) => (prev === upcoming ? prev : upcoming));
      }

      // Animate bouncing cursor + word progress sweeps directly on DOM refs
      const cursorOuter = cursorOuterRef.current;
      const cursorInner = cursorInnerRef.current;
      const mode = cursorModeRef.current;

      if (foundLineIdx >= 0 && lines[foundLineIdx] && cursorOuter && cursorInner) {
        const line = lines[foundLineIdx];
        const words = line.words;
        const rects = wordRectsRef.current;

        // Compute active word index
        let activeWordIdx = -1;
        for (let i = 0; i < words.length; i++) {
          if (t >= words[i].start) {
            activeWordIdx = i;
          } else {
            break;
          }
        }

        // Apply CSS highlight classes & intra-word fill progress
        for (let i = 0; i < words.length; i++) {
          const el = wordRefs.current[i];
          if (!el) continue;
          const w = words[i];
          const progress =
            t <= w.start ? 0 : t >= w.end ? 1 : clamp((t - w.start) / Math.max(0.05, w.end - w.start), 0, 1);

          el.style.setProperty('--word-progress', progress.toFixed(3));
          const isPast = t >= w.end && i !== activeWordIdx;
          const isCurr = i === activeWordIdx && t < Math.max(w.end + 0.14, (words[i + 1]?.start ?? w.end + 0.14));
          el.classList.toggle('is-past', isPast);
          el.classList.toggle('is-active', isCurr);
        }

        if (rects.length === words.length && rects.length > 0) {
          let x = rects[0].cx;
          let y = rects[0].top;
          let scaleX = 1;
          let scaleY = 1;
          let rot = 0;
          let opacity = 1;
          let inFlight = false;

          if (activeWordIdx === -1) {
            // Lead-in glide onto the first word
            const leadFrac = clamp((t - (words[0].start - 0.48)) / 0.48, 0, 1);
            const ease = 1 - Math.pow(1 - leadFrac, 3);
            x = rects[0].cx - (1 - ease) * 38;
            y = rects[0].top - Math.sin(leadFrac * Math.PI) * 32 - (1 - ease) * 14;
            opacity = clamp(leadFrac * 1.4, 0, 1);
            if (mode === 'stone') {
              rot = -120 * (1 - ease);
            }
          } else {
            const currW = words[activeWordIdx];
            const currR = rects[activeWordIdx];
            const nextW = words[activeWordIdx + 1];
            const nextR = rects[activeWordIdx + 1];

            // Spawn smoke burst once each time the cursor lands on a new word
            if (activeWordIdx !== lastWordIndexRef.current && isPlaying) {
              spawnLandingBurst(currR.cx, currR.top, mode);
            }
            lastWordIndexRef.current = activeWordIdx;

            const sinceLand = Math.max(0, t - currW.start);
            if (nextW && nextR) {
              const segDur = Math.max(0.08, nextW.start - currW.start);
              const u = clamp(sinceLand / segDur, 0, 1);
              const dx = nextR.cx - currR.cx;
              const dy = nextR.top - currR.top;
              const dist = Math.hypot(dx, dy);
              // Parabolic arc height scales smoothly with hop distance
              const arcH = clamp(24 + dist * 0.16, 26, 56);

              x = currR.cx + dx * u;
              y = currR.top + dy * u - 4 * arcH * u * (1 - u);
              inFlight = u > 0.08 && u < 0.92;

              // Squash-and-stretch on landing, slight vertical stretch mid-air
              if (sinceLand < 0.14) {
                const k = 1 - sinceLand / 0.14;
                scaleX = 1 + 0.24 * k;
                scaleY = 1 - 0.24 * k;
              } else {
                const air = Math.sin(u * Math.PI);
                scaleX = 1 - 0.08 * air;
                scaleY = 1 + 0.12 * air;
              }

              if (mode === 'stone') {
                // Continuous rolling rotation across the line!
                rot = (activeWordIdx + u) * 180;
              } else if (mode === 'star') {
                rot = Math.sin(u * Math.PI) * (dx >= 0 ? 18 : -18);
              } else {
                // Subtle playful tilt for steam puff
                rot = Math.sin(u * Math.PI) * (dx >= 0 ? 9 : -9);
              }
            } else {
              // Last word in the line: gentle landing squash then float bob
              x = currR.cx;
              const endOffset = Math.max(0, t - currW.end);
              y = currR.top - Math.sin(Math.min(1, endOffset * 3) * Math.PI) * 10 - Math.sin(now * 0.008) * 3;
              if (sinceLand < 0.16) {
                const k = 1 - sinceLand / 0.16;
                scaleX = 1 + 0.26 * k;
                scaleY = 1 - 0.26 * k;
              }
              if (mode === 'stone') {
                rot = activeWordIdx * 180 + Math.min(90, sinceLand * 120);
              }
              opacity = endOffset > 0.55 ? clamp(1 - (endOffset - 0.55) / 0.35, 0, 1) : 1;
            }
          }

          cursorOuter.style.opacity = opacity.toFixed(3);
          cursorOuter.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
          cursorInner.style.transform = `rotate(${rot.toFixed(1)}deg) scale(${scaleX.toFixed(3)}, ${scaleY.toFixed(3)})`;

          // Emit soft trailing smoke wisps along the hop arc
          if (isPlaying && inFlight && now - lastTrailTimeRef.current > (mode === 'steam' ? 42 : 68)) {
            lastTrailTimeRef.current = now;
            spawnTrailWisp(x, y, mode);
          }
        }
      } else if (cursorOuter && cursorInner) {
        // Instrumental / intro: gently bob near center-top of stage
        const stage = stageRef.current;
        const w = stage ? stage.clientWidth : 360;
        const cx = w / 2 + Math.sin(now * 0.0018) * 26;
        const cy = 62 + Math.sin(now * 0.0042) * 8;
        cursorOuter.style.opacity = '0.92';
        cursorOuter.style.transform = `translate3d(${cx.toFixed(1)}px, ${cy.toFixed(1)}px, 0)`;
        cursorInner.style.transform =
          mode === 'stone'
            ? `rotate(${((now * 0.12) % 360).toFixed(1)}deg)`
            : `scale(${(1 + Math.sin(now * 0.005) * 0.05).toFixed(3)})`;
      }

      // Render smoke / sparkle particles onto canvas
      const canvas = canvasRef.current;
      const ctx = canvas?.getContext('2d');
      if (canvas && ctx) {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        ctx.clearRect(0, 0, canvas.width / dpr, canvas.height / dpr);
        const list = particlesRef.current;
        for (let i = list.length - 1; i >= 0; i--) {
          const p = list[i];
          p.life += dt;
          if (p.life >= p.maxLife) {
            list.splice(i, 1);
            continue;
          }
          const frac = p.life / p.maxLife;
          p.x += p.vx * dt;
          p.y += p.vy * dt;
          p.vx *= 0.96;
          const radius = mode === 'steam' ? p.r * (0.85 + frac * 1.15) : p.r * (1 - frac * 0.55);
          const alpha = p.alpha * (1 - frac);
          ctx.globalAlpha = Math.max(0, alpha);
          ctx.fillStyle = p.color;
          ctx.beginPath();
          ctx.arc(p.x, p.y, Math.max(0.5, radius), 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }

      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [lines, videoRef, spawnLandingBurst, spawnTrailWisp]);

  const activeLine = activeLineIdx >= 0 ? lines[activeLineIdx] : null;
  const nextLine = nextLineIdx >= 0 && nextLineIdx < lines.length ? lines[nextLineIdx] : null;

  return (
    <div
      ref={stageRef}
      className={`singalong-stage ${overlayMode ? 'is-overlay' : ''} ${overlayMode && chromeVisible ? 'with-chrome' : ''}`}
    >
      {/* Smoke trail canvas */}
      <canvas ref={canvasRef} className="puff-canvas" aria-hidden="true" />

      {/* Bouncing steam puff / rolling white stone / star */}
      <div ref={cursorOuterRef} className="puff-cursor-layer" aria-hidden="true">
        <div ref={cursorInnerRef} className="puff-cursor-inner">
          <CursorGlyph mode={cursorMode} />
        </div>
      </div>

      {activeLine && !overlayMode && (
        <div className="speaker-badge" style={{ background: activeLine.speakerColor }}>
          <span>🚂</span>
          <span>{activeLine.speaker}</span>
        </div>
      )}

      {!isInterlude && activeLine ? (
        <div className="lyric-line-active">
          {overlayMode && (
            <span className="speaker-badge-inline" style={{ background: activeLine.speakerColor }}>
              🚂 {activeLine.speaker}
            </span>
          )}
          {activeLine.words.map((w, idx) => (
            <span
              key={`${activeLine.id}-${idx}`}
              ref={(el) => {
                wordRefs.current[idx] = el;
              }}
              className="lyric-word"
            >
              {w.text}
              <span className="lyric-word-fill" aria-hidden="true">
                {w.text}
              </span>
            </span>
          ))}
        </div>
      ) : (
        <div className="lyric-interlude">
          <span>♪</span>
          <span>Nhạc dạo...</span>
          <span>♪</span>
        </div>
      )}

      {nextLine && (
        <div className="lyric-line-next">
          {nextLine.words.map((w) => w.text).join(' ')}
        </div>
      )}

      {lines.length > 0 && !overlayMode && (
        <div className="lyric-progress-dots">
          {activeLineIdx >= 0 ? `Câu ${activeLineIdx + 1} / ${lines.length}` : 'Chuẩn bị hát nhé!'}
        </div>
      )}
    </div>
  );
};
