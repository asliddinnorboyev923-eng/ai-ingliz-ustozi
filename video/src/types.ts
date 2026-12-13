export type SceneKind = "intro" | "board" | "example" | "outro";

export interface Scene {
  kind: SceneKind;
  duration: number; // soniya
  text_uz: string;
  text_en: string;
  title?: string;
  lines?: string[];
  dialog?: [string, string][];
  heygen?: boolean;
  /** Ixtiyoriy: shu sahna uchun ovoz (TTS yoki yozilgan) — public/ ichidagi fayl yoki URL */
  audio?: string;
}

export interface LessonProps {
  slug: string;
  title: string;
  title_en: string;
  scenes: Scene[];
  /** HeyGen avatar videosi (kirish sahnasi uchun). Bo'sh bo'lsa — joy egallovchi ko'rsatiladi. */
  heygenVideo?: string;
  fps: number;
  [key: string]: unknown;
}

export interface SegmentTiming {
  order: number;
  kind: SceneKind;
  start_seconds: number;
  end_seconds: number;
  text_uz: string;
  text_en: string;
}
