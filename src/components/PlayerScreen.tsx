import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Capacitor } from '@capacitor/core';
import {
  ChevronLeft,
  Maximize2,
  Minimize2,
  Moon,
  Music,
  Pause,
  Play,
  Repeat,
  RotateCcw,
  RotateCw,
  SkipBack,
  SkipForward,
  SlidersHorizontal,
  Volume2,
  VolumeX,
} from 'lucide-react';
import type { CursorMode, SongData } from '../types/song';
import { formatTime } from '../data/songs';
import { SingAlongStage } from './SingAlongStage';

interface PlayerScreenProps {
  song: SongData;
  songIndex: number;
  totalSongs: number;
  warmFilter: boolean;
  onToggleWarmFilter: () => void;
  onBack: () => void;
  onOpenSync: () => void;
  onNextSong: () => void;
  onPrevSong: () => void;
}

const CURSOR_OPTIONS: { mode: CursorMode; label: string; emoji: string }[] = [
  { mode: 'steam', label: 'Khói tàu', emoji: '💨' },
  { mode: 'stone', label: 'Đá trắng', emoji: '🪨' },
  { mode: 'star', label: 'Ngôi sao', emoji: '⭐' },
];

function checkIsLandscape(): boolean {
  if (typeof window === 'undefined') return true;
  return window.innerWidth > window.innerHeight || window.innerWidth >= 700;
}

export const PlayerScreen: React.FC<PlayerScreenProps> = ({
  song,
  songIndex,
  totalSongs,
  warmFilter,
  onToggleWarmFilter,
  onBack,
  onOpenSync,
  onNextSong,
  onPrevSong,
}) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const hideTimerRef = useRef<number | null>(null);
  const isNative = Capacitor.isNativePlatform();

  const [cursorMode, setCursorMode] = useState<CursorMode>(song.defaultCursor || 'steam');
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [isLooping, setIsLooping] = useState(false);
  const [playbackRate, setPlaybackRate] = useState<0.75 | 1>(1);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(song.duration || 0);
  const [isLandscape, setIsLandscape] = useState<boolean>(checkIsLandscape);
  const [chromeVisible, setChromeVisible] = useState<boolean>(true);
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);

  // Track viewport orientation & browser fullscreen state
  useEffect(() => {
    const onResize = () => setIsLandscape(checkIsLandscape());
    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
    window.addEventListener('resize', onResize);
    window.addEventListener('orientationchange', onResize);
    document.addEventListener('fullscreenchange', onFsChange);
    return () => {
      window.removeEventListener('resize', onResize);
      window.removeEventListener('orientationchange', onResize);
      document.removeEventListener('fullscreenchange', onFsChange);
    };
  }, []);

  const clearHideTimer = useCallback(() => {
    if (hideTimerRef.current !== null) {
      window.clearTimeout(hideTimerRef.current);
      hideTimerRef.current = null;
    }
  }, []);

  const scheduleAutoHide = useCallback(() => {
    clearHideTimer();
    if (!isLandscape || !isPlaying) return;
    hideTimerRef.current = window.setTimeout(() => {
      setChromeVisible(false);
    }, 3200);
  }, [clearHideTimer, isLandscape, isPlaying]);

  useEffect(() => {
    if (!isLandscape || !isPlaying) {
      clearHideTimer();
      setChromeVisible(true);
      return;
    }
    scheduleAutoHide();
    return clearHideTimer;
  }, [isLandscape, isPlaying, scheduleAutoHide, clearHideTimer]);

  const revealChrome = useCallback(() => {
    setChromeVisible(true);
    scheduleAutoHide();
  }, [scheduleAutoHide]);

  // Auto-play immediately when selecting a song from the list or advancing
  useEffect(() => {
    const v = videoRef.current;
    setCurrentTime(0);
    setDuration(song.duration || 0);
    setCursorMode(song.defaultCursor || 'steam');
    setChromeVisible(true);
    if (!v) return;
    v.currentTime = 0;
    v.playbackRate = playbackRate;
    const playPromise = v.play();
    if (playPromise && typeof playPromise.catch === 'function') {
      playPromise.catch(() => {
        // Browser may block unmuted autoplay until direct tap
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [song.id]);

  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    v.playbackRate = playbackRate;
  }, [playbackRate]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.code === 'Space' && !(e.target instanceof HTMLInputElement)) {
        e.preventDefault();
        togglePlay();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const togglePlay = () => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused || v.ended) {
      v.play().catch(() => {});
    } else {
      v.pause();
    }
  };

  const handleStageTap = () => {
    if (isLandscape) {
      if (chromeVisible && isPlaying) {
        clearHideTimer();
        setChromeVisible(false);
      } else {
        revealChrome();
      }
    } else {
      togglePlay();
    }
  };

  const seekBy = (delta: number) => {
    const v = videoRef.current;
    if (!v) return;
    v.currentTime = Math.max(0, Math.min(v.duration || duration, v.currentTime + delta));
    setCurrentTime(v.currentTime);
    revealChrome();
  };

  const handleScrub = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseFloat(e.target.value);
    const v = videoRef.current;
    if (v) {
      v.currentTime = val;
    }
    setCurrentTime(val);
    revealChrome();
  };

  const toggleSpeed = () => {
    setPlaybackRate((prev) => (prev === 1 ? 0.75 : 1));
    revealChrome();
  };

  const toggleBrowserFullscreen = async () => {
    try {
      if (!document.fullscreenElement) {
        await document.documentElement.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch {
      // Ignore if fullscreen API unsupported
    }
    revealChrome();
  };

  const chromeHidden = isLandscape && !chromeVisible && isPlaying;

  return (
    <div
      className={`player-screen ${isLandscape ? 'is-landscape' : ''} ${chromeHidden ? 'chrome-hidden' : ''}`}
      onMouseMove={isLandscape ? () => { if (!chromeVisible) revealChrome(); } : undefined}
    >
      <header className="kuri-topbar player-topbar" onClick={(e) => e.stopPropagation()}>
        <div className="kuri-topbar-left" style={{ flex: 1 }}>
          <button type="button" className="btn-icon-pill" onClick={onBack} aria-label="Quay lại danh sách">
            <ChevronLeft size={20} />
          </button>
          <div className="player-title-wrap">
            <div className="player-song-title">{song.title}</div>
            {totalSongs > 1 && (
              <div className="player-song-sub">
                Bài {songIndex + 1} / {totalSongs}
              </div>
            )}
          </div>
        </div>

        {isLandscape && (
          <div className="cursor-pills in-topbar" role="group" aria-label="Chọn kiểu hiệu ứng nảy">
            {CURSOR_OPTIONS.map((opt) => (
              <button
                key={opt.mode}
                type="button"
                className={`cursor-pill ${cursorMode === opt.mode ? 'active' : ''}`}
                onClick={() => {
                  setCursorMode(opt.mode);
                  revealChrome();
                }}
              >
                {opt.emoji} <span className="cursor-pill-text">{opt.label}</span>
              </button>
            ))}
          </div>
        )}

        <div className="kuri-topbar-right">
          <button
            type="button"
            className={`btn-pill ${playbackRate === 0.75 ? 'active' : ''}`}
            onClick={toggleSpeed}
            title="Chỉnh tốc độ hát"
          >
            {playbackRate === 1 ? '1x' : '0.75x'}
          </button>
          <button
            type="button"
            className={`btn-icon-pill ${warmFilter ? 'active' : ''}`}
            onClick={() => {
              onToggleWarmFilter();
              revealChrome();
            }}
            title="Dịu mắt"
            aria-label="Dịu mắt"
          >
            <Moon size={16} />
          </button>
          <button
            type="button"
            className="btn-icon-pill"
            onClick={onOpenSync}
            title="Căn nhịp từng chữ"
            aria-label="Căn nhịp từng chữ"
          >
            <SlidersHorizontal size={16} />
          </button>
          {!isNative && (
            <button
              type="button"
              className="btn-icon-pill"
              onClick={toggleBrowserFullscreen}
              title={isFullscreen ? 'Thoát toàn màn hình' : 'Toàn màn hình'}
              aria-label={isFullscreen ? 'Thoát toàn màn hình' : 'Toàn màn hình'}
            >
              {isFullscreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
            </button>
          )}
        </div>
      </header>

      {!isLandscape && (
        <div className="player-toolbar-strip">
          <div className="cursor-pills" role="group" aria-label="Chọn kiểu hiệu ứng nảy">
            {CURSOR_OPTIONS.map((opt) => (
              <button
                key={opt.mode}
                type="button"
                className={`cursor-pill ${cursorMode === opt.mode ? 'active' : ''}`}
                onClick={() => setCursorMode(opt.mode)}
              >
                {opt.emoji} {opt.label}
              </button>
            ))}
          </div>
        </div>
      )}

      <main className="player-main">
        <div className="video-stage">
          {song.isAudioOnly && (
            <div className="audio-poster-bg">
              <Music size={56} />
              <div style={{ fontFamily: 'Fredoka, sans-serif', fontSize: '1.2rem' }}>{song.title}</div>
            </div>
          )}

          <video
            ref={videoRef}
            className="video-el"
            src={song.videoUrl}
            poster={song.posterUrl}
            playsInline
            autoPlay
            loop={isLooping}
            muted={isMuted}
            preload="auto"
            onLoadedMetadata={(e) => {
              const dur = e.currentTarget.duration;
              if (Number.isFinite(dur) && dur > 0) setDuration(dur);
            }}
            onPlay={() => setIsPlaying(true)}
            onPause={() => setIsPlaying(false)}
            onEnded={() => {
              setIsPlaying(false);
              if (!isLooping && totalSongs > 1) {
                onNextSong();
              }
            }}
            onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
          />

          <div className="video-tap-overlay" onClick={handleStageTap}>
            {!isPlaying && (
              <button
                type="button"
                className="video-big-play"
                onClick={(e) => {
                  e.stopPropagation();
                  togglePlay();
                }}
                aria-label="Phát bài hát"
              >
                <Play size={32} fill="currentColor" style={{ marginLeft: 3 }} />
              </button>
            )}
          </div>

          {!isLandscape && (
            <button
              type="button"
              className="video-mute-btn"
              onClick={(e) => {
                e.stopPropagation();
                setIsMuted((m) => !m);
              }}
              aria-label={isMuted ? 'Bật tiếng' : 'Tắt tiếng'}
            >
              {isMuted ? <VolumeX size={17} /> : <Volume2 size={17} />}
            </button>
          )}
        </div>

        <SingAlongStage
          videoRef={videoRef}
          lines={song.lines}
          cursorMode={cursorMode}
          overlayMode={isLandscape}
          chromeVisible={!chromeHidden}
        />

        <footer className="transport-bar" onClick={(e) => e.stopPropagation()}>
          <div className="transport-inner">
            <div className="scrubber-row">
              <span className="time-label">{formatTime(currentTime)}</span>
              <input
                type="range"
                className="scrubber-input"
                min={0}
                max={Math.max(1, duration)}
                step={0.05}
                value={Math.min(currentTime, duration || 1)}
                onChange={handleScrub}
                aria-label="Thanh tua bài hát"
              />
              <span className="time-label right">{formatTime(duration)}</span>
            </div>

            <div className="controls-row">
              <button
                type="button"
                className="ctrl-btn"
                onClick={() => {
                  onPrevSong();
                  revealChrome();
                }}
                title="Bài trước"
                aria-label="Bài trước"
                disabled={totalSongs <= 1}
              >
                <SkipBack size={18} />
              </button>

              <button
                type="button"
                className="ctrl-btn"
                onClick={() => seekBy(-5)}
                title="Lùi 5 giây"
                aria-label="Lùi 5 giây"
              >
                <RotateCcw size={17} />
              </button>

              <button
                type="button"
                className="ctrl-btn-play"
                onClick={() => {
                  togglePlay();
                  revealChrome();
                }}
                aria-label={isPlaying ? 'Tạm dừng' : 'Phát'}
              >
                {isPlaying ? (
                  <Pause size={24} fill="currentColor" />
                ) : (
                  <Play size={24} fill="currentColor" style={{ marginLeft: 3 }} />
                )}
              </button>

              <button
                type="button"
                className="ctrl-btn"
                onClick={() => seekBy(5)}
                title="Tiến 5 giây"
                aria-label="Tiến 5 giây"
              >
                <RotateCw size={17} />
              </button>

              <button
                type="button"
                className="ctrl-btn"
                onClick={() => {
                  onNextSong();
                  revealChrome();
                }}
                title="Bài tiếp theo"
                aria-label="Bài tiếp theo"
                disabled={totalSongs <= 1}
              >
                <SkipForward size={18} />
              </button>

              <button
                type="button"
                className={`ctrl-btn ctrl-btn-sm ${isLooping ? 'active' : ''}`}
                onClick={() => {
                  setIsLooping((l) => !l);
                  revealChrome();
                }}
                title={isLooping ? 'Đang lặp 1 bài' : 'Tự chuyển bài tiếp'}
                aria-label="Lặp lại bài hát"
              >
                <Repeat size={16} />
              </button>

              {isLandscape && (
                <button
                  type="button"
                  className="ctrl-btn ctrl-btn-sm"
                  onClick={() => {
                    setIsMuted((m) => !m);
                    revealChrome();
                  }}
                  aria-label={isMuted ? 'Bật tiếng' : 'Tắt tiếng'}
                >
                  {isMuted ? <VolumeX size={16} /> : <Volume2 size={16} />}
                </button>
              )}
            </div>
          </div>
        </footer>
      </main>
    </div>
  );
};
