import React, { useEffect, useState } from 'react';
import { Capacitor } from '@capacitor/core';
import { App as CapApp } from '@capacitor/app';
import type { AppScreen, LyricLine, SongData } from './types/song';
import { clearLyricsOverride, loadBuiltInSongs, saveLyricsOverride } from './data/songs';
import { PhoneFrame } from './components/PhoneFrame';
import { LibraryScreen } from './components/LibraryScreen';
import { PlayerScreen } from './components/PlayerScreen';
import { SyncStudio } from './components/SyncStudio';

export const App: React.FC = () => {
  const [songs, setSongs] = useState<SongData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [screen, setScreen] = useState<AppScreen>('library');
  const [activeSongId, setActiveSongId] = useState<string | null>(null);
  const [warmFilter, setWarmFilter] = useState(false);

  useEffect(() => {
    loadBuiltInSongs()
      .then((loaded) => {
        setSongs(loaded);
        setLoading(false);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Lỗi tải danh sách bài hát');
        setLoading(false);
      });
  }, []);

  // Android hardware back button returns to list instead of exiting the app
  useEffect(() => {
    if (!Capacitor.isNativePlatform()) return;
    const listener = CapApp.addListener('backButton', () => {
      setScreen((prev) => {
        if (prev === 'sync') return 'player';
        if (prev === 'player') return 'library';
        CapApp.exitApp();
        return prev;
      });
    });
    return () => {
      listener.then((h) => h.remove());
    };
  }, []);

  const activeIdx = Math.max(
    0,
    songs.findIndex((s) => s.id === activeSongId),
  );
  const activeSong = songs[activeIdx] ?? songs[0] ?? null;

  const handlePlaySong = (song: SongData) => {
    setActiveSongId(song.id);
    setScreen('player');
  };

  const handleOpenSync = (song: SongData) => {
    setActiveSongId(song.id);
    setScreen('sync');
  };

  const handleAddLocalSong = (song: SongData) => {
    setSongs((prev) => [song, ...prev]);
    setActiveSongId(song.id);
  };

  const handleNextSong = () => {
    if (songs.length <= 1) return;
    const next = songs[(activeIdx + 1) % songs.length];
    setActiveSongId(next.id);
  };

  const handlePrevSong = () => {
    if (songs.length <= 1) return;
    const prev = songs[(activeIdx - 1 + songs.length) % songs.length];
    setActiveSongId(prev.id);
  };

  const handleSaveLines = (songId: string, lines: LyricLine[]) => {
    saveLyricsOverride(songId, lines);
    setSongs((prev) => prev.map((s) => (s.id === songId ? { ...s, lines } : s)));
  };

  const handleResetLines = async (songId: string): Promise<LyricLine[]> => {
    clearLyricsOverride(songId);
    const fresh = await loadBuiltInSongs();
    const target = fresh.find((f) => f.id === songId);
    if (target) {
      setSongs((prev) => prev.map((s) => (s.id === songId ? target : s)));
      return target.lines;
    }
    return songs.find((s) => s.id === songId)?.lines ?? [];
  };

  return (
    <PhoneFrame warmFilter={warmFilter}>
      {loading && (
        <div
          style={{
            flex: 1,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 800,
            color: '#6f6659',
          }}
        >
          Đang tải thư viện KuriMusic...
        </div>
      )}

      {!loading && error && (
        <div
          style={{
            flex: 1,
            padding: 24,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            textAlign: 'center',
            fontWeight: 700,
            color: '#b91c1c',
          }}
        >
          {error}
        </div>
      )}

      {!loading && !error && screen === 'library' && (
        <LibraryScreen
          songs={songs}
          warmFilter={warmFilter}
          onToggleWarmFilter={() => setWarmFilter((v) => !v)}
          onPlaySong={handlePlaySong}
          onOpenSync={handleOpenSync}
          onAddLocalSong={handleAddLocalSong}
        />
      )}

      {!loading && !error && screen === 'player' && activeSong && (
        <PlayerScreen
          song={activeSong}
          songIndex={activeIdx}
          totalSongs={songs.length}
          warmFilter={warmFilter}
          onToggleWarmFilter={() => setWarmFilter((v) => !v)}
          onBack={() => setScreen('library')}
          onOpenSync={() => setScreen('sync')}
          onNextSong={handleNextSong}
          onPrevSong={handlePrevSong}
        />
      )}

      {!loading && !error && screen === 'sync' && activeSong && (
        <SyncStudio
          song={activeSong}
          onSaveLines={(lines) => handleSaveLines(activeSong.id, lines)}
          onResetLines={() => handleResetLines(activeSong.id)}
          onBack={() => setScreen('player')}
        />
      )}
    </PhoneFrame>
  );
};

export default App;
