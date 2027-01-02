export interface OtaUpdateEvent {
  status: 'idle' | 'checking' | 'downloading' | 'ready' | 'apk-required' | 'up-to-date' | 'error';
  version?: string;
  commit?: string;
  message?: string;
}

interface KuriOtaBridge {
  checkForUpdate: () => void;
  applyUpdate: () => void;
  openApkDownload?: () => void;
  cacheVideo?: (songId: string, remoteUrl: string) => void;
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

export function triggerOtaCheck(): void {
  window.KuriOta?.checkForUpdate();
}

export function applyOtaReload(): void {
  window.KuriOta?.applyUpdate();
}

export function openApkDownload(): void {
  window.KuriOta?.openApkDownload?.();
}

export function cacheRemoteVideo(songId: string, remoteUrl: string): void {
  window.KuriOta?.cacheVideo?.(songId, remoteUrl);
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
