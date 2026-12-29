export type CursorMode = 'steam' | 'stone' | 'star';

export type PlayMode = 'auto-next' | 'shuffle' | 'repeat-one';

export type AppScreen = 'library' | 'player' | 'sync';

export interface LyricWord {
  text: string;
  start: number;
  end: number;
}

export interface LyricLine {
  id: string;
  speaker: string;
  speakerColor: string;
  start: number;
  end: number;
  words: LyricWord[];
}

export interface SongData {
  id: string;
  title: string;
  subtitle: string;
  videoUrl: string;
  posterUrl?: string;
  duration: number;
  defaultCursor: CursorMode;
  lines: LyricLine[];
  isLocal?: boolean;
  isAudioOnly?: boolean;
}
