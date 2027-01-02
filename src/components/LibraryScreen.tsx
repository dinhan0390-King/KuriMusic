import React, { useEffect, useMemo, useRef, useState } from 'react';
import { ChevronLeft, Folder, Moon, Music, Play, Plus, RefreshCw, Search, Shuffle, SlidersHorizontal, Upload, X } from 'lucide-react';
import type { LibraryFolder, PlayMode, SongData } from '../types/song';
import { formatTime, hasLyricsOverride, parsePlainLyricsToLines } from '../data/songs';
import {
  APK_DOWNLOAD_URL,
  applyOtaReload,
  getOfflineMediaStatus,
  isOtaSupported,
  normalizeSearchText,
  openApkDownload,
  supportsOfflineVideoSync,
  triggerOfflineVideoSync,
  triggerOtaCheck,
  type MediaSyncEvent,
  type OtaUpdateEvent,
} from '../utils/ota';
import { KuriMusicLogo } from './CursorIcon';

interface LibraryScreenProps {
  songs: SongData[];
  activeFolder: LibraryFolder;
  onSelectFolder: (folder: LibraryFolder) => void;
  warmFilter: boolean;
  onToggleWarmFilter: () => void;
  onPlaySong: (song: SongData, list?: SongData[]) => void;
  onStartPlaylist: (list: SongData[], mode: PlayMode) => void;
  onOpenSync: (song: SongData) => void;
  onAddLocalSong: (song: SongData) => void;
}

export const LibraryScreen: React.FC<LibraryScreenProps> = ({
  songs,
  activeFolder,
  onSelectFolder,
  warmFilter,
  onToggleWarmFilter,
  onPlaySong,
  onStartPlaylist,
  onOpenSync,
  onAddLocalSong,
}) => {
  const [showAddModal, setShowAddModal] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [newTitle, setNewTitle] = useState('');
  const [newLyrics, setNewLyrics] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [otaEvent, setOtaEvent] = useState<OtaUpdateEvent | null>(null);
  const [mediaSync, setMediaSync] = useState<MediaSyncEvent | null>(null);
  const [dismissOldApkBanner, setDismissOldApkBanner] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const otaTimerRef = useRef<number | null>(null);
  const mediaTimerRef = useRef<number | null>(null);
  const otaSupported = isOtaSupported();
  const offlineSyncSupported = supportsOfflineVideoSync();

  useEffect(() => {
    const onOta = (e: Event) => {
      const detail = (e as CustomEvent<OtaUpdateEvent>).detail;
      if (!detail) return;
      setOtaEvent(detail);
      if (otaTimerRef.current !== null) {
        window.clearTimeout(otaTimerRef.current);
        otaTimerRef.current = null;
      }
      if (detail.status === 'up-to-date' || detail.status === 'error') {
        otaTimerRef.current = window.setTimeout(() => {
          setOtaEvent(null);
          otaTimerRef.current = null;
        }, 3200);
      }
    };
    const onMediaSync = (e: Event) => {
      const detail = (e as CustomEvent<MediaSyncEvent>).detail;
      if (!detail) return;
      setMediaSync(detail);
      if (mediaTimerRef.current !== null) {
        window.clearTimeout(mediaTimerRef.current);
        mediaTimerRef.current = null;
      }
      if (detail.status === 'done') {
        mediaTimerRef.current = window.setTimeout(() => {
          setMediaSync(null);
          mediaTimerRef.current = null;
        }, 5000);
      }
    };
    window.addEventListener('kuri-ota-status', onOta);
    window.addEventListener('kuri-media-sync', onMediaSync);

    if (offlineSyncSupported) {
      const st = getOfflineMediaStatus();
      if (!st.syncing && (st.missingCount ?? 0) > 0) {
        setMediaSync({
          status: 'error',
          missingCount: st.missingCount,
          message: `Còn ${st.missingCount} bài mới chưa lưu offline về máy.`,
        });
      }
    }

    return () => {
      window.removeEventListener('kuri-ota-status', onOta);
      window.removeEventListener('kuri-media-sync', onMediaSync);
      if (otaTimerRef.current !== null) {
        window.clearTimeout(otaTimerRef.current);
      }
      if (mediaTimerRef.current !== null) {
        window.clearTimeout(mediaTimerRef.current);
      }
    };
  }, [offlineSyncSupported]);

  const ghibliSongs = useMemo(
    () => songs.filter((s) => !s.isLocal && (s.category === 'ghibli' || /ghibli/i.test(s.subtitle || ''))),
    [songs],
  );

  const thomasSongs = useMemo(
    () => songs.filter((s) => !s.isLocal && s.category !== 'ghibli' && !/ghibli/i.test(s.subtitle || '')),
    [songs],
  );

  const localSongs = useMemo(() => songs.filter((s) => s.isLocal), [songs]);

  const folderSongs = useMemo(() => {
    if (activeFolder === 'ghibli') return ghibliSongs;
    if (activeFolder === 'thomas') return thomasSongs;
    return songs;
  }, [activeFolder, ghibliSongs, thomasSongs, songs]);

  const isSearching = searchQuery.trim().length > 0;
  const showFolderHome = activeFolder === 'root' && !isSearching;

  const filteredSongs = useMemo(() => {
    const q = normalizeSearchText(searchQuery.trim());
    const pool = activeFolder === 'root' ? songs : folderSongs;
    if (!q) return pool;
    return pool.filter(
      (s) =>
        normalizeSearchText(s.title).includes(q) ||
        normalizeSearchText(s.subtitle).includes(q),
    );
  }, [activeFolder, folderSongs, songs, searchQuery]);

  const ghibliPreviews = useMemo(
    () => ['sanpo', 'itsumo-nando-demo', 'kaze-ni-naru']
      .map((id) => ghibliSongs.find((s) => s.id === id)?.posterUrl)
      .filter((u): u is string => Boolean(u)),
    [ghibliSongs],
  );

  const thomasPreviews = useMemo(
    () => ['what-brave-engines-do', 'good-as-new', 'welcome-to-sodor']
      .map((id) => thomasSongs.find((s) => s.id === id)?.posterUrl)
      .filter((u): u is string => Boolean(u)),
    [thomasSongs],
  );

  const ghibliCover =
    ghibliSongs.find((s) => s.id === 'gake-no-ue-no-ponyo')?.posterUrl ??
    ghibliSongs[0]?.posterUrl;

  const thomasCover =
    thomasSongs.find((s) => s.id === 'all-engines-go-theme')?.posterUrl ??
    thomasSongs[0]?.posterUrl;

  const handleCreateLocal = () => {
    if (!selectedFile) return;
    const isAudio = selectedFile.type.startsWith('audio/');
    const url = URL.createObjectURL(selectedFile);
    const title = newTitle.trim() || selectedFile.name.replace(/\.[^.]+$/, '');
    const id = `local-${Date.now()}`;
    const song: SongData = {
      id,
      title,
      subtitle: isAudio ? 'File nhạc từ máy' : 'Video từ máy',
      videoUrl: url,
      duration: 60,
      defaultCursor: 'steam',
      lines: parsePlainLyricsToLines(newLyrics, 60),
      isLocal: true,
      isAudioOnly: isAudio,
    };
    onAddLocalSong(song);
    setShowAddModal(false);
    setNewTitle('');
    setNewLyrics('');
    setSelectedFile(null);
    onOpenSync(song);
  };

  return (
    <div className="library-screen">
      <header className="kuri-topbar">
        <div className="library-brand">
          <KuriMusicLogo size={36} />
          <div>
            <div className="library-brand-name">KuriMusic</div>
            <div className="library-brand-sub">
              {songs.length} bài hát HD • {ghibliSongs.length} Ghibli • {thomasSongs.length} Thomas
            </div>
          </div>
        </div>
        <div className="kuri-topbar-right">
          {otaSupported && (
            <button
              type="button"
              className={`btn-icon-pill ${
                otaEvent?.status === 'checking' || otaEvent?.status === 'downloading'
                  ? 'is-spinning'
                  : otaEvent?.status === 'ready' || otaEvent?.status === 'apk-required'
                    ? 'active'
                    : ''
              }`}
              onClick={() => {
                if (otaEvent?.status === 'ready') {
                  applyOtaReload();
                } else if (otaEvent?.status === 'apk-required') {
                  openApkDownload();
                } else {
                  triggerOtaCheck();
                }
              }}
              title="Kiểm tra cập nhật tự động"
              aria-label="Kiểm tra cập nhật"
            >
              <RefreshCw size={16} />
            </button>
          )}
          <button
            type="button"
            className={`btn-icon-pill ${warmFilter ? 'active' : ''}`}
            onClick={onToggleWarmFilter}
            title="Bộ lọc dịu mắt"
            aria-label="Bộ lọc dịu mắt"
          >
            <Moon size={17} />
          </button>
        </div>
      </header>

      <div className="library-scroll">
        {otaEvent && otaEvent.status !== 'idle' && (
          <div className={`ota-banner is-${otaEvent.status}`} role="status">
            <span className="ota-banner-text">
              {otaEvent.message ||
                (otaEvent.status === 'ready'
                  ? `Đã có bản cập nhật mới ${otaEvent.version ?? ''}`
                  : 'Đang kiểm tra cập nhật...')}
            </span>
            {otaEvent.status === 'ready' && (
              <button
                type="button"
                className="ota-banner-btn"
                onClick={applyOtaReload}
              >
                Tải lại ngay
              </button>
            )}
            {otaEvent.status === 'apk-required' && (
              <button
                type="button"
                className="ota-banner-btn"
                onClick={openApkDownload}
              >
                Tải APK mới
              </button>
            )}
          </div>
        )}
        {mediaSync && mediaSync.status !== 'idle' && (
          <div className={`ota-banner is-${mediaSync.status === 'done' ? 'ready' : mediaSync.status}`} role="status">
            <span className="ota-banner-text">{mediaSync.message}</span>
            {mediaSync.status === 'error' && (
              <button
                type="button"
                className="ota-banner-btn"
                onClick={triggerOfflineVideoSync}
              >
                Tải offline
              </button>
            )}
          </div>
        )}
        {otaSupported && !offlineSyncSupported && !dismissOldApkBanner && (
          <div className="ota-banner is-apk-required" role="status">
            <span className="ota-banner-text">
              Bản APK hiện tại chưa tự tải video mới về máy để xem offline. Cài APK v2.6.1 (1 lần cuối) để có sẵn 93 bài offline và tự tải bài mới về máy từ sau đó!
            </span>
            <a
              href={APK_DOWNLOAD_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="ota-banner-btn"
            >
              Tải APK v2.6.1
            </a>
            <button
              type="button"
              className="ota-banner-close"
              onClick={() => setDismissOldApkBanner(true)}
              aria-label="Đóng thông báo"
            >
              <X size={14} />
            </button>
          </div>
        )}
        {(songs.length > 6 || songs.length > 1) && (
          <div className="search-toolbar">
            {songs.length > 6 && (
              <div className="search-box">
                <Search size={16} className="search-icon" aria-hidden="true" />
                <input
                  type="text"
                  className="search-input"
                  placeholder="Tìm bài hát..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  aria-label="Tìm bài hát"
                />
                {searchQuery && (
                  <button
                    type="button"
                    className="search-clear"
                    onClick={() => setSearchQuery('')}
                    aria-label="Xóa tìm kiếm"
                  >
                    <X size={15} />
                  </button>
                )}
              </div>
            )}
            <div className="toolbar-actions">
              <button
                type="button"
                className="btn-play-all"
                onClick={() => {
                  const pool = filteredSongs.length > 0 ? filteredSongs : songs;
                  onStartPlaylist(pool, 'auto-next');
                }}
                title="Phát tất cả theo thứ tự"
              >
                <Play size={14} fill="currentColor" />
                <span>Phát tất cả</span>
              </button>
              <button
                type="button"
                className="btn-shuffle"
                onClick={() => {
                  const pool = filteredSongs.length > 0 ? filteredSongs : songs;
                  onStartPlaylist(pool, 'shuffle');
                }}
                title="Phát ngẫu nhiên cả danh sách"
              >
                <Shuffle size={15} />
                <span>Ngẫu nhiên</span>
              </button>
            </div>
          </div>
        )}

        {showFolderHome ? (
          <>
            <div className="folders-grid">
              <article
                className="folder-card is-ghibli"
                role="button"
                tabIndex={0}
                onClick={() => onSelectFolder('ghibli')}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectFolder('ghibli');
                  }
                }}
              >
                <div className="folder-cover-wrap">
                  {ghibliCover ? (
                    <img src={ghibliCover} alt="Studio Ghibli" className="folder-cover" />
                  ) : (
                    <div className="song-poster-fallback">
                      <Music size={52} />
                    </div>
                  )}
                  <div className="folder-count-badge">
                    <Folder size={13} />
                    <span>{ghibliSongs.length} bài HD</span>
                  </div>
                  <div className="folder-thumbs-strip" aria-hidden="true">
                    {ghibliPreviews.map((url) => (
                      <img key={url} src={url} alt="" className="folder-mini-thumb" />
                    ))}
                  </div>
                </div>
                <div className="folder-body">
                  <div className="folder-meta-col">
                    <h2 className="folder-title">Studio Ghibli</h2>
                    <p className="folder-subtitle">Nhạc phim hoạt hình Nhật</p>
                  </div>
                  <button
                    type="button"
                    className="folder-play-btn"
                    onClick={(e) => {
                      e.stopPropagation();
                      onStartPlaylist(ghibliSongs, 'auto-next');
                    }}
                    aria-label="Phát tất cả Studio Ghibli"
                  >
                    <Play size={14} fill="currentColor" />
                    <span>Phát tất cả</span>
                  </button>
                </div>
              </article>

              <article
                className="folder-card is-thomas"
                role="button"
                tabIndex={0}
                onClick={() => onSelectFolder('thomas')}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectFolder('thomas');
                  }
                }}
              >
                <div className="folder-cover-wrap">
                  {thomasCover ? (
                    <img src={thomasCover} alt="Thomas & Friends" className="folder-cover" />
                  ) : (
                    <div className="song-poster-fallback">
                      <Music size={52} />
                    </div>
                  )}
                  <div className="folder-count-badge">
                    <Folder size={13} />
                    <span>{thomasSongs.length} bài HD</span>
                  </div>
                  <div className="folder-thumbs-strip" aria-hidden="true">
                    {thomasPreviews.map((url) => (
                      <img key={url} src={url} alt="" className="folder-mini-thumb" />
                    ))}
                  </div>
                </div>
                <div className="folder-body">
                  <div className="folder-meta-col">
                    <h2 className="folder-title">Thomas &amp; Friends</h2>
                    <p className="folder-subtitle">Đoàn tàu All Engines Go</p>
                  </div>
                  <button
                    type="button"
                    className="folder-play-btn"
                    onClick={(e) => {
                      e.stopPropagation();
                      onStartPlaylist(thomasSongs, 'auto-next');
                    }}
                    aria-label="Phát tất cả Thomas & Friends"
                  >
                    <Play size={14} fill="currentColor" />
                    <span>Phát tất cả</span>
                  </button>
                </div>
              </article>
            </div>

            {localSongs.length > 0 && (
              <div className="songs-grid">
                {localSongs.map((song) => (
                  <article
                    key={song.id}
                    className="song-card is-tappable"
                    role="button"
                    tabIndex={0}
                    onClick={() => onPlaySong(song, localSongs)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onPlaySong(song, localSongs);
                      }
                    }}
                  >
                    <div className="song-body compact">
                      <div className="song-meta-col">
                        <h2 className="song-title">{song.title}</h2>
                        <p className="song-subtitle">{song.subtitle}</p>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            )}

            <button
              type="button"
              className="btn-view-all-songs"
              onClick={() => onSelectFolder('all')}
            >
              Xem tất cả {songs.length} bài hát
            </button>
          </>
        ) : (
          <>
            <div className="folder-nav-bar">
              <button
                type="button"
                className="folder-back-btn"
                onClick={() => {
                  setSearchQuery('');
                  onSelectFolder('root');
                }}
              >
                <ChevronLeft size={16} />
                <span>Thư mục</span>
              </button>
              <div className="folder-tabs" role="tablist" aria-label="Chọn thư mục bài hát">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeFolder === 'ghibli'}
                  className={`folder-tab-pill is-ghibli ${activeFolder === 'ghibli' ? 'active' : ''}`}
                  onClick={() => onSelectFolder('ghibli')}
                >
                  Studio Ghibli ({ghibliSongs.length})
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeFolder === 'thomas'}
                  className={`folder-tab-pill is-thomas ${activeFolder === 'thomas' ? 'active' : ''}`}
                  onClick={() => onSelectFolder('thomas')}
                >
                  Thomas &amp; Friends ({thomasSongs.length})
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeFolder === 'all' || (activeFolder === 'root' && isSearching)}
                  className={`folder-tab-pill ${activeFolder === 'all' || (activeFolder === 'root' && isSearching) ? 'active' : ''}`}
                  onClick={() => onSelectFolder('all')}
                >
                  Tất cả ({songs.length})
                </button>
              </div>
            </div>

            <div className="songs-grid">
              {filteredSongs.map((song) => {
                const customSynced = hasLyricsOverride(song.id);
                return (
                  <article
                    key={song.id}
                    className="song-card is-tappable"
                    role="button"
                    tabIndex={0}
                    onClick={() => onPlaySong(song, filteredSongs)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onPlaySong(song, filteredSongs);
                      }
                    }}
                  >
                    <div className="song-poster-wrap">
                      {song.posterUrl ? (
                        <img src={song.posterUrl} alt={song.title} className="song-poster" loading="lazy" />
                      ) : (
                        <div className="song-poster-fallback">
                          <Music size={48} />
                        </div>
                      )}
                      <div className="song-poster-play-pill" aria-hidden="true">
                        <Play size={18} fill="currentColor" style={{ marginLeft: 2 }} />
                      </div>
                      <div className="song-synced-badge">
                        <span>HD</span>
                        <span>•</span>
                        <span>{customSynced ? 'Đã căn tay' : 'Khớp lời'}</span>
                      </div>
                      <div className="song-duration-badge">{formatTime(song.duration)}</div>
                    </div>

                    <div className="song-body compact">
                      <div className="song-meta-col">
                        <h2 className="song-title">{song.title}</h2>
                        <p className="song-subtitle">{song.subtitle}</p>
                      </div>
                      <button
                        type="button"
                        className="btn-card-sync"
                        onClick={(e) => {
                          e.stopPropagation();
                          onOpenSync(song);
                        }}
                        title="Căn nhịp từng chữ"
                        aria-label={`Căn nhịp ${song.title}`}
                      >
                        <SlidersHorizontal size={16} />
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>

            {songs.length > 6 && filteredSongs.length === 0 && (
              <div className="search-empty">Không tìm thấy bài hát phù hợp với "{searchQuery}"</div>
            )}
          </>
        )}

        <button type="button" className="add-song-card" onClick={() => setShowAddModal(true)}>
          <Plus size={22} color="#0284c7" />
          <div className="add-song-title">Thêm bài hát từ máy</div>
          <div className="add-song-hint">Chọn file MP4 hoặc MP3 để thêm vào danh sách</div>
        </button>
      </div>

      {showAddModal && (
        <div className="modal-backdrop" onClick={() => setShowAddModal(false)}>
          <div className="modal-sheet" onClick={(e) => e.stopPropagation()}>
            <h3 className="modal-title">Thêm bài hát mới</h3>

            <div>
              <label className="field-label">Chọn file video/nhạc (MP4 / MP3)</label>
              <input
                ref={fileInputRef}
                type="file"
                accept="video/mp4,video/webm,audio/*"
                style={{ display: 'none' }}
                onChange={(e) => {
                  const f = e.target.files?.[0] || null;
                  setSelectedFile(f);
                  if (f && !newTitle) {
                    setNewTitle(f.name.replace(/\.[^.]+$/, ''));
                  }
                }}
              />
              <button
                type="button"
                className="btn-secondary-card"
                style={{ width: '100%' }}
                onClick={() => fileInputRef.current?.click()}
              >
                <Upload size={16} />
                <span>{selectedFile ? selectedFile.name : 'Chọn file từ máy...'}</span>
              </button>
            </div>

            <div>
              <label className="field-label">Tên bài hát</label>
              <input
                className="field-input"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Ví dụ: What Brave Engines Do"
              />
            </div>

            <div>
              <label className="field-label">Lời bài hát (mỗi dòng 1 câu ngắn)</label>
              <textarea
                className="field-textarea"
                value={newLyrics}
                onChange={(e) => setNewLyrics(e.target.value)}
                placeholder={'Racing backwards down the track\nLoop-de-loops, no looking back'}
              />
            </div>

            <div className="song-actions">
              <button
                type="button"
                className="btn-secondary-card"
                onClick={() => setShowAddModal(false)}
              >
                Đóng
              </button>
              <button
                type="button"
                className="btn-primary-play"
                disabled={!selectedFile}
                style={{ opacity: selectedFile ? 1 : 0.45 }}
                onClick={handleCreateLocal}
              >
                Tạo & Căn nhịp
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
