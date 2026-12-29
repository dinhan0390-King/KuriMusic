import React, { useEffect, useRef, useState } from 'react';
import {
  ChevronLeft,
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
  const [cursorMode, setCursorMode] = useState<CursorMode>(song.defaultCursor || 'steam');
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [isLooping, setIsLooping] = useState(false);
  const [playbackRate, setPlaybackRate] = useState<0.75 | 1>(1);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(song.duration || 0);

  // Auto-play immediately when selecting a song from the list or advancing
  useEffect(() => {
    const v = videoRef.current;
    setCurrentTime(0);
    setDuration(song.duration || 0);
    setCursorMode(song.defaultCursor || 'steam');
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

  const seekBy = (delta: number) => {
    const v = videoRef.current;
    if (!v) return;
    v.currentTime = Math.max(0, Math.min(v.duration || duration, v.currentTime + delta));
    setCurrentTime(v.currentTime);
  };

  const handleScrub = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseFloat(e.target.value);
    const v = videoRef.current;
    if (v) {
      v.currentTime = val;
    }
    setCurrentTime(val);
  };

  const toggleSpeed = () => {
    setPlaybackRate((prev) => (prev === 1 ? 0.75 : 1));
  };

  return (
    <div className="player-screen">
      <header className="kuri-topbar">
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
            onClick={onToggleWarmFilter}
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
        </div>
      </header>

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

          <div className="video-tap-overlay" onClick={togglePlay}>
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
                <Play size={30} fill="currentColor" style={{ marginLeft: 3 }} />
              </button>
            )}
          </div>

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
        </div>

        <SingAlongStage videoRef={videoRef} lines={song.lines} cursorMode={cursorMode} />

        <footer className="transport-bar">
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
                onClick={onPrevSong}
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
                onClick={togglePlay}
                aria-label={isPlaying ? 'Tạm dừng' : 'Phát'}
              >
                {isPlaying ? (
                  <Pause size={26} fill="currentColor" />
                ) : (
                  <Play size={26} fill="currentColor" style={{ marginLeft: 3 }} />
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
                onClick={onNextSong}
                title="Bài tiếp theo"
                aria-label="Bài tiếp theo"
                disabled={totalSongs <= 1}
              >
                <SkipForward size={18} />
              </button>

              <button
                type="button"
                className={`ctrl-btn ctrl-btn-sm ${isLooping ? 'active' : ''}`}
                onClick={() => setIsLooping((l) => !l)}
                title={isLooping ? 'Đang lặp 1 bài' : 'Tự chuyển bài tiếp'}
                aria-label="Lặp lại bài hát"
              >
                <Repeat size={16} />
              </button>
            </div>
          </div>
        </footer>
      </main>
    </div>
  );
};
