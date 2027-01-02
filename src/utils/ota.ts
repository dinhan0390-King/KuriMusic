export const APK_DOWNLOAD_URL =
  'https://github.com/dinhan0390-King/KuriMusic/releases/download/latest/KuriMusic.apk';

export interface OtaUpdateEvent {
  status: 'idle' | 'checking' | 'downloading' | 'ready' | 'apk-required' | 'up-to-date' | 'error';
  version?: string;
  commit?: string;
  message?: string;
}

export interface MediaSyncEvent {
  status: 'idle' | 'syncing' | 'done' | 'error';
  completed?: number;
  total?: number;
  missingCount?: number;
  currentTitle?: string;
  message?: string;
}

export interface OfflineMediaStatus {
  supported: boolean;
  syncing?: boolean;
  totalCount?: number;
  cachedCount?: number;
  missingCount?: number;
}

interface KuriOtaBridge {
  checkForUpdate: () => void;
  applyUpdate: () => void;
  openApkDownload?: () => void;
  cacheVideo?: (songId: string, remoteUrl: string) => void;
  syncOfflineVideos?: () => void;
  getOfflineMediaStatus?: () => string;
  getCurrentInfo: () => string;
}

declare global {
  interface Window {
    KuriOta?: KuriOtaBridge;
  }
}

export function isOtaSupported(): boolean {
  return typeof window !== 'undefined' && Boolean(window.KuriOta);
}

export function supportsOfflineVideoSync(): boolean {
  return typeof window !== 'undefined' && typeof window.KuriOta?.syncOfflineVideos === 'function';
}

export function triggerOtaCheck(): void {
  window.KuriOta?.checkForUpdate();
}

export function applyOtaReload(): void {
  window.KuriOta?.applyUpdate();
}

export function openApkDownload(): void {
  if (typeof window !== 'undefined' && window.KuriOta?.openApkDownload) {
    window.KuriOta.openApkDownload();
    return;
  }
  if (typeof window !== 'undefined') {
    window.open(APK_DOWNLOAD_URL, '_blank', 'noopener,noreferrer');
  }
}

export function cacheRemoteVideo(songId: string, remoteUrl: string): void {
  window.KuriOta?.cacheVideo?.(songId, remoteUrl);
}

export function triggerOfflineVideoSync(): void {
  window.KuriOta?.syncOfflineVideos?.();
}

export function getOfflineMediaStatus(): OfflineMediaStatus {
  if (!supportsOfflineVideoSync()) {
    return { supported: false };
  }
  try {
    const raw = window.KuriOta?.getOfflineMediaStatus?.();
    if (!raw) return { supported: true };
    return JSON.parse(raw) as OfflineMediaStatus;
  } catch {
    return { supported: true };
  }
}

export function getOtaCurrentInfo(): { version?: string; commit?: string; otaActive?: boolean } {
  try {
    const raw = window.KuriOta?.getCurrentInfo();
    if (!raw) return {};
    return JSON.parse(raw) as { version?: string; commit?: string; otaActive?: boolean };
  } catch {
    return {};
  }
}

export function normalizeSearchText(text: string): string {
  return text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd');
}
