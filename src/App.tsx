import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Capacitor } from '@capacitor/core';
import { App as CapApp } from '@capacitor/app';
import type { AppScreen, LibraryFolder, LyricLine, PlayMode, SongData } from './types/song';
import { clearLyricsOverride, loadBuiltInSongs, saveLyricsOverride } from './data/songs';
import { PhoneFrame } from './components/PhoneFrame';
import { LibraryScreen } from './components/LibraryScreen';
import { PlayerScreen } from './components/PlayerScreen';
import { SyncStudio } from './components/SyncStudio';

const PLAY_MODE_ORDER: PlayMode[] = ['auto-next', 'shuffle', 'repeat-one'];

export const App: React.FC = () => {
  const [songs, setSongs] = useState<SongData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [screen, setScreen] = useState<AppScreen>('library');
  const [activeFolder, setActiveFolder] = useState<LibraryFolder>('root');
  const [activeSongId, setActiveSongId] = useState<string | null>(null);
  const [playMode, setPlayMode] = useState<PlayMode>('auto-next');
  const [queueIds, setQueueIds] = useState<string[] | null>(null);
  const [warmFilter, setWarmFilter] = useState(false);
  const historyRef = useRef<string[]>([]);
  const activeFolderRef = useRef<LibraryFolder>('root');
  activeFolderRef.current = activeFolder;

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

  // Android hardware back button navigates sync -> player -> folder -> root -> exit
  useEffect(() => {
    if (!Capacitor.isNativePlatform()) return;
    const listener = CapApp.addListener('backButton', () => {
      setScreen((prev) => {
        if (prev === 'sync') return 'player';
        if (prev === 'player') return 'library';
        if (activeFolderRef.current !== 'root') {
          setActiveFolder('root');
          return 'library';
        }
        CapApp.exitApp();
        return prev;
      });
    });
    return () => {
      listener.then((h) => h.remove());
    };
  }, []);

  const activeQueue = useMemo(() => {
    if (queueIds && queueIds.length > 0) {
      const byId = new Map(songs.map((s) => [s.id, s]));
      const resolved = queueIds
        .map((id) => byId.get(id))
        .filter((s): s is SongData => Boolean(s));
      if (resolved.length > 0) return resolved;
    }
    return songs;
  }, [songs, queueIds]);

  const activeIdx = Math.max(
    0,
    activeQueue.findIndex((s) => s.id === activeSongId),
  );
  const activeSong = activeQueue[activeIdx] ?? songs[0] ?? null;

  const pushHistory = useCallback((songId: string) => {
    const prev = historyRef.current;
    if (prev[prev.length - 1] === songId) return;
    historyRef.current = [...prev.slice(-24), songId];
  }, []);

  const handlePlaySong = useCallback(
    (song: SongData, list?: SongData[]) => {
      if (list && list.length > 0 && list.length < songs.length) {
        setQueueIds(list.map((s) => s.id));
      } else {
        setQueueIds(null);
      }
      historyRef.current = [song.id];
      setActiveSongId(song.id);
      setScreen('player');
    },
    [songs.length],
  );

  const handleStartPlaylist = useCallback(
    (list: SongData[], mode: PlayMode) => {
      const pool = list.length > 0 ? list : songs;
      if (pool.length === 0) return;
      if (list.length > 0 && list.length < songs.length) {
        setQueueIds(list.map((s) => s.id));
      } else {
        setQueueIds(null);
      }
      setPlayMode(mode);
      const picked =
        mode === 'shuffle'
          ? pool[Math.floor(Math.random() * pool.length)]
          : pool[0];
      historyRef.current = [picked.id];
      setActiveSongId(picked.id);
      setScreen('player');
    },
    [songs],
  );

  const handleCyclePlayMode = useCallback(() => {
    setPlayMode((prev) => {
      const idx = PLAY_MODE_ORDER.indexOf(prev);
      return PLAY_MODE_ORDER[(idx + 1) % PLAY_MODE_ORDER.length];
    });
  }, []);

  const handleOpenSync = (song: SongData) => {
    setActiveSongId(song.id);
    setScreen('sync');
  };

  const handleAddLocalSong = (song: SongData) => {
    setSongs((prev) => [song, ...prev]);
    setQueueIds(null);
    setActiveSongId(song.id);
  };

  const handleNextSong = useCallback(() => {
    if (activeQueue.length <= 1 || !activeSong) return;
    if (playMode === 'shuffle') {
      const recentWindow = Math.min(10, activeQueue.length - 1);
      const recentSet = new Set(historyRef.current.slice(-recentWindow));
      let candidates = activeQueue.filter(
        (s) => s.id !== activeSong.id && !recentSet.has(s.id),
      );
      if (candidates.length === 0) {
        candidates = activeQueue.filter((s) => s.id !== activeSong.id);
        historyRef.current = [activeSong.id];
      }
      const next =
        candidates[Math.floor(Math.random() * candidates.length)] ??
        activeQueue[(activeIdx + 1) % activeQueue.length];
      pushHistory(next.id);
      setActiveSongId(next.id);
      return;
    }
    const next = activeQueue[(activeIdx + 1) % activeQueue.length];
    pushHistory(next.id);
    setActiveSongId(next.id);
  }, [activeIdx, activeQueue, activeSong, playMode, pushHistory]);

  const handlePrevSong = useCallback(() => {
    if (activeQueue.length <= 1) return;
    if (playMode === 'shuffle' && historyRef.current.length > 1) {
      const nextHistory = historyRef.current.slice(0, -1);
      const prevId = nextHistory[nextHistory.length - 1];
      const match = activeQueue.find((s) => s.id === prevId);
      if (match) {
        historyRef.current = nextHistory;
        setActiveSongId(match.id);
        return;
      }
    }
    const prev = activeQueue[(activeIdx - 1 + activeQueue.length) % activeQueue.length];
    pushHistory(prev.id);
    setActiveSongId(prev.id);
  }, [activeIdx, activeQueue, playMode, pushHistory]);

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
          activeFolder={activeFolder}
          onSelectFolder={setActiveFolder}
          warmFilter={warmFilter}
          onToggleWarmFilter={() => setWarmFilter((v) => !v)}
          onPlaySong={handlePlaySong}
          onStartPlaylist={handleStartPlaylist}
          onOpenSync={handleOpenSync}
          onAddLocalSong={handleAddLocalSong}
        />
      )}

      {!loading && !error && screen === 'player' && activeSong && (
        <PlayerScreen
          song={activeSong}
          songIndex={activeIdx}
          totalSongs={activeQueue.length}
          playMode={playMode}
          onCyclePlayMode={handleCyclePlayMode}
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
