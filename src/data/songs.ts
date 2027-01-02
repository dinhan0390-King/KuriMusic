import type { LyricLine, SongData } from '../types/song';

const STORAGE_PREFIX = 'kurimusic_lyrics_';

export async function loadBuiltInSongs(): Promise<SongData[]> {
  let paths: string[] = ['songs/good-as-new/lyrics.json'];
  try {
    const catRes = await fetch('songs/catalog.json');
    if (catRes.ok) {
      const list = (await catRes.json()) as string[];
      if (Array.isArray(list) && list.length > 0) {
        paths = list;
      }
    }
  } catch {
    // Fallback to single built-in song if catalog.json not yet present
  }

  const settled = await Promise.allSettled(
    paths.map(async (p) => {
      const res = await fetch(p);
      if (!res.ok) {
        throw new Error(`Không tải được ${p} (${res.status})`);
      }
      const song = (await res.json()) as SongData;
      const derivedCategory =
        song.category ?? (/ghibli/i.test(song.subtitle || '') ? 'ghibli' : 'thomas');
      return applySavedOverride({ ...song, category: derivedCategory });
    }),
  );

  const results: SongData[] = [];
  for (let i = 0; i < settled.length; i++) {
    const r = settled[i];
    if (r.status === 'fulfilled') {
      results.push(r.value);
    } else {
      console.warn(`Bỏ qua bài hát lỗi (${paths[i]}):`, r.reason);
    }
  }

  if (results.length === 0) {
    throw new Error('Không tải được danh sách bài hát nào.');
  }

  return results;
}

export function applySavedOverride(song: SongData): SongData {
  try {
    const raw = localStorage.getItem(`${STORAGE_PREFIX}${song.id}`);
    if (!raw) return song;
    const savedLines = JSON.parse(raw) as LyricLine[];
    if (!Array.isArray(savedLines) || savedLines.length === 0) return song;
    return { ...song, lines: savedLines };
  } catch {
    return song;
  }
}

export function saveLyricsOverride(songId: string, lines: LyricLine[]): void {
  try {
    localStorage.setItem(`${STORAGE_PREFIX}${songId}`, JSON.stringify(lines));
  } catch {
    // Ignore storage quota errors
  }
}

export function clearLyricsOverride(songId: string): void {
  try {
    localStorage.removeItem(`${STORAGE_PREFIX}${songId}`);
  } catch {
    // Ignore
  }
}

export function hasLyricsOverride(songId: string): boolean {
  try {
    return Boolean(localStorage.getItem(`${STORAGE_PREFIX}${songId}`));
  } catch {
    return false;
  }
}

export function formatTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return '0:00';
  const total = Math.floor(sec);
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export function parsePlainLyricsToLines(rawText: string, duration: number): LyricLine[] {
  const rawLines = rawText
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);

  if (rawLines.length === 0) {
    return [
      {
        id: 'line-1',
        speaker: 'Hát theo',
        speakerColor: '#38bdf8',
        start: 1,
        end: 4,
        words: [
          { text: 'Chưa', start: 1, end: 2 },
          { text: 'có', start: 2, end: 3 },
          { text: 'lời', start: 3, end: 4 },
        ],
      },
    ];
  }

  const allWords = rawLines.flatMap((line) => line.split(/\s+/).filter(Boolean));
  const usableDur = Math.max(10, (duration || 60) - 2);
  const step = usableDur / Math.max(1, allWords.length);

  let cursor = 1;
  return rawLines.map((line, idx) => {
    const tokens = line.split(/\s+/).filter(Boolean);
    const words = tokens.map((text) => {
      const start = Number(cursor.toFixed(3));
      const end = Number((cursor + Math.max(0.25, step * 0.9)).toFixed(3));
      cursor += step;
      return { text, start, end };
    });
    return {
      id: `local-line-${idx + 1}`,
      speaker: 'Hát theo',
      speakerColor: '#38bdf8',
      start: words[0].start,
      end: words[words.length - 1].end,
      words,
    };
  });
}

export function exportLyricsJson(song: SongData): void {
  const blob = new Blob([JSON.stringify(song, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${song.id}-lyrics.json`;
  a.click();
  URL.revokeObjectURL(url);
}
