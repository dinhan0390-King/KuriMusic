import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ChevronLeft, Download, Pause, Play, RotateCcw, Save } from 'lucide-react';
import type { LyricLine, SongData } from '../types/song';
import { exportLyricsJson, formatTime } from '../data/songs';

interface SyncStudioProps {
  song: SongData;
  onSaveLines: (lines: LyricLine[]) => void;
  onResetLines: () => Promise<LyricLine[]>;
  onBack: () => void;
}

interface FlatWordRef {
  lineIdx: number;
  wordIdx: number;
  text: string;
}

function cloneLines(lines: LyricLine[]): LyricLine[] {
  return lines.map((l) => ({
    ...l,
    words: l.words.map((w) => ({ ...w })),
  }));
}

export const SyncStudio: React.FC<SyncStudioProps> = ({
  song,
  onSaveLines,
  onResetLines,
  onBack,
}) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const chipRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const noticeTimerRef = useRef<number | null>(null);
  const tapNextWordRef = useRef<() => void>(() => {});

  const [draftLines, setDraftLines] = useState<LyricLine[]>(() => cloneLines(song.lines));
  const [cursorIdx, setCursorIdx] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const showNotice = useCallback((msg: string) => {
    if (noticeTimerRef.current !== null) {
      window.clearTimeout(noticeTimerRef.current);
    }
    setSavedNotice(msg);
    noticeTimerRef.current = window.setTimeout(() => {
      setSavedNotice(null);
      noticeTimerRef.current = null;
    }, 2000);
  }, []);

  useEffect(() => {
    return () => {
      if (noticeTimerRef.current !== null) {
        window.clearTimeout(noticeTimerRef.current);
      }
    };
  }, []);

  // Reset draft if song changes while SyncStudio stays mounted
  useEffect(() => {
    setDraftLines(cloneLines(song.lines));
    setCursorIdx(0);
    setSavedNotice(null);
    chipRefs.current = [];
  }, [song.id, song.lines]);

  const flatWords = useMemo<FlatWordRef[]>(() => {
    const out: FlatWordRef[] = [];
    draftLines.forEach((line, lineIdx) => {
      line.words.forEach((w, wordIdx) => {
        out.push({ lineIdx, wordIdx, text: w.text });
      });
    });
    return out;
  }, [draftLines]);

  const tapNextWord = useCallback(() => {
    const v = videoRef.current;
    if (!v || cursorIdx >= flatWords.length) return;
    const now = Number(v.currentTime.toFixed(3));
    const target = flatWords[cursorIdx];

    setDraftLines((prev) => {
      const next = prev.slice();
      const currLineOrig = next[target.lineIdx];
      const currWords = currLineOrig.words.map((w) => ({ ...w }));
      currWords[target.wordIdx].start = now;
      currWords[target.wordIdx].end = Number((now + 0.45).toFixed(3));
      const updatedCurrLine: LyricLine = {
        ...currLineOrig,
        words: currWords,
        start: currWords[0].start,
        end: currWords[currWords.length - 1].end,
      };
      next[target.lineIdx] = updatedCurrLine;

      if (cursorIdx > 0) {
        const prevRef = flatWords[cursorIdx - 1];
        const prevLine = next[prevRef.lineIdx];
        const prevWords =
          prevRef.lineIdx === target.lineIdx
            ? updatedCurrLine.words
            : prevLine.words.map((w) => ({ ...w }));
        const prevWord = prevWords[prevRef.wordIdx];
        if (now > prevWord.start + 0.05) {
          prevWord.end = Number(Math.min(prevWord.start + 1.2, now).toFixed(3));
        }
        next[prevRef.lineIdx] = {
          ...prevLine,
          words: prevWords,
          start: prevWords[0].start,
          end: prevWords[prevWords.length - 1].end,
        };
      }
      return next;
    });

    setCursorIdx((i) => Math.min(flatWords.length, i + 1));
  }, [cursorIdx, flatWords]);

  tapNextWordRef.current = tapNextWord;

  useEffect(() => {
    const el = chipRefs.current[cursorIdx];
    el?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [cursorIdx]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat) return;
      const t = e.target;
      if (
        t instanceof HTMLInputElement ||
        t instanceof HTMLTextAreaElement ||
        t instanceof HTMLButtonElement ||
        t instanceof HTMLSelectElement
      ) {
        return;
      }
      if (e.code === 'Space') {
        e.preventDefault();
        tapNextWordRef.current();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const handleTogglePlay = () => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) v.play().catch(() => {});
    else v.pause();
  };

  const handleSave = () => {
    onSaveLines(draftLines);
    showNotice('Đã lưu nhịp mới!');
  };

  const handleRestartSync = () => {
    const v = videoRef.current;
    if (v) {
      v.currentTime = 0;
      v.pause();
    }
    setCursorIdx(0);
  };

  const nextWordText = flatWords[cursorIdx]?.text ?? 'Hoàn tất!';
  const activeLineIdx = flatWords[cursorIdx]?.lineIdx ?? -1;

  let runningFlat = 0;

  return (
    <div className="sync-screen">
      <header className="kuri-topbar">
        <div className="kuri-topbar-left" style={{ flex: 1 }}>
          <button type="button" className="btn-icon-pill" onClick={onBack} aria-label="Quay lại">
            <ChevronLeft size={20} />
          </button>
          <div className="player-title-wrap">
            <div className="player-song-title">Căn nhịp: {song.title}</div>
          </div>
        </div>
        <button type="button" className="btn-pill" onClick={handleTogglePlay}>
          {isPlaying ? <Pause size={14} /> : <Play size={14} />}
          <span>{isPlaying ? 'Tạm dừng' : 'Phát'}</span>
        </button>
      </header>

      <div className="sync-video-wrap">
        <video
          ref={videoRef}
          className="video-el"
          src={song.videoUrl}
          poster={song.posterUrl}
          controls
          playsInline
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
        />
      </div>

      <div className="sync-info-bar">
        <span>
          Đã căn: {cursorIdx} / {flatWords.length} từ
        </span>
        <span>{savedNotice || 'Bấm Space hoặc nút bên dưới theo từng chữ'}</span>
      </div>

      <div className="sync-word-list">
        {draftLines.map((line, lIdx) => (
          <div key={line.id} className={`sync-line-card ${lIdx === activeLineIdx ? 'is-current-line' : ''}`}>
            <div className="sync-line-meta">
              <span>{line.speaker}</span>
              <span>
                {formatTime(line.start)} – {formatTime(line.end)}
              </span>
            </div>
            <div className="sync-words-row">
              {line.words.map((w, wIdx) => {
                const flatIndex = runningFlat++;
                const isDone = flatIndex < cursorIdx;
                const isNext = flatIndex === cursorIdx;
                return (
                  <span
                    key={`${line.id}-${wIdx}`}
                    ref={(el) => {
                      chipRefs.current[flatIndex] = el;
                    }}
                    className={`sync-word-chip ${isDone ? 'is-done' : ''} ${isNext ? 'is-next' : ''}`}
                    onClick={() => {
                      setCursorIdx(flatIndex);
                      if (videoRef.current) {
                        videoRef.current.currentTime = Math.max(0, w.start - 0.5);
                      }
                    }}
                  >
                    <span>{w.text}</span>
                    <small>{w.start.toFixed(1)}s</small>
                  </span>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      <footer className="sync-footer">
        <button type="button" className="btn-tap-sync" onClick={tapNextWord}>
          {cursorIdx < flatWords.length ? `CHẠM THEO TỪ: "${nextWordText}" (Space)` : '🎉 Đã xong tất cả các từ!'}
        </button>

        <div className="sync-footer-actions">
          <button type="button" className="sync-action-btn" onClick={handleRestartSync}>
            <RotateCcw size={14} />
            <span>Từ đầu</span>
          </button>
          <button
            type="button"
            className="sync-action-btn"
            onClick={async () => {
              try {
                const fresh = await onResetLines();
                setDraftLines(cloneLines(fresh));
                setCursorIdx(0);
                showNotice('Đã khôi phục mặc định');
              } catch {
                showNotice('Không thể khôi phục mặc định');
              }
            }}
          >
            <span>Mặc định</span>
          </button>
          <button type="button" className="sync-action-btn" onClick={() => exportLyricsJson({ ...song, lines: draftLines })}>
            <Download size={14} />
            <span>JSON</span>
          </button>
          <button type="button" className="sync-action-btn save" onClick={handleSave}>
            <Save size={14} />
            <span>Lưu</span>
          </button>
        </div>
      </footer>
    </div>
  );
};
