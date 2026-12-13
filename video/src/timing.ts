import type { Scene, SegmentTiming } from "./types";

export const DEFAULT_SCENE_SECONDS = 10;

/** Backenddagi build_segments bilan bir xil hisob: "Ustozdan so'rash" video soniyasini to'g'ri sahnaga bog'laydi. */
export function buildSegments(scenes: Scene[]): SegmentTiming[] {
  let t = 0;
  return scenes.map((sc, i) => {
    const dur = Number(sc.duration ?? DEFAULT_SCENE_SECONDS);
    const seg = {
      order: i,
      kind: sc.kind ?? "board",
      start_seconds: t,
      end_seconds: t + dur,
      text_uz: sc.text_uz ?? "",
      text_en: sc.text_en ?? "",
    };
    t += dur;
    return seg;
  });
}

export function totalSeconds(scenes: Scene[]): number {
  return scenes.reduce((s, sc) => s + Number(sc.duration ?? DEFAULT_SCENE_SECONDS), 0);
}

export function toFrames(seconds: number, fps: number): number {
  return Math.max(1, Math.round(seconds * fps));
}
