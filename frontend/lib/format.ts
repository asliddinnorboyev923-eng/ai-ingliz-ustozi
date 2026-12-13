import type { AIError, Persona, Segment } from "./types";

export const PERSONAS: { key: Persona; name: string; about: string }[] = [
  { key: "hazilkash", name: "Hazilkash", about: "Kulib-kuldirib o'rgatadi" },
  { key: "qattiqqol", name: "Qattiqqo'l", about: "Qisqa, aniq, talabchan" },
  { key: "mehribon", name: "Mehribon", about: "Sabrli, ko'p maqtaydi" },
  { key: "sarguzashtchi", name: "Sarguzashtchi", about: "Har darsni sarguzashtga aylantiradi" },
];

export function personaName(key: string): string {
  return PERSONAS.find((p) => p.key === key)?.name ?? key;
}

export function formatSeconds(total: number): string {
  const s = Math.max(0, Math.round(total));
  const m = Math.floor(s / 60);
  return `${m}:${String(s % 60).padStart(2, "0")}`;
}

export function minutesLeft(seconds: number): string {
  const m = Math.floor(Math.max(0, seconds) / 60);
  return `${m} daqiqa`;
}

export function segmentAt(segments: Segment[], second: number): Segment | undefined {
  return segments.find((s) => second >= s.start_seconds && second < s.end_seconds) ?? segments[segments.length - 1];
}

export interface TextPiece {
  text: string;
  error?: AIError;
}

/** Yozma matnni xato joylari bo'yicha bo'laklarga ajratadi (ekranda qizil belgilash uchun). */
export function highlightPieces(text: string, errors: AIError[]): TextPiece[] {
  const located = errors
    .filter((e) => typeof e.start === "number" && typeof e.end === "number" && e.start! >= 0 && e.end! > e.start!)
    .sort((a, b) => a.start! - b.start!);
  const pieces: TextPiece[] = [];
  let cursor = 0;
  for (const err of located) {
    if (err.start! < cursor || err.end! > text.length) continue; // ustma-ust tushganini tashlab ketamiz
    if (err.start! > cursor) pieces.push({ text: text.slice(cursor, err.start) });
    pieces.push({ text: text.slice(err.start, err.end), error: err });
    cursor = err.end!;
  }
  if (cursor < text.length) pieces.push({ text: text.slice(cursor) });
  return pieces;
}

export function countSentences(text: string): number {
  return text
    .split(/[.!?]+/)
    .map((s) => s.trim())
    .filter((s) => /[a-zA-Z]/.test(s)).length;
}

export function scoreColor(score: number | null | undefined): "good" | "ok" | "low" | "none" {
  if (score === null || score === undefined) return "none";
  if (score >= 8) return "good";
  if (score >= 5) return "ok";
  return "low";
}

export function uzs(amount: number): string {
  return `${Math.round(amount).toLocaleString("ru-RU").replace(/ /g, " ")} so'm`;
}

export function relativeDay(iso: string | null): string {
  if (!iso) return "hali yo'q";
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000);
  if (days <= 0) return "bugun";
  if (days === 1) return "kecha";
  return `${days} kun oldin`;
}
