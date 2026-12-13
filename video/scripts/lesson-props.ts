import { readFileSync } from "node:fs";
import path from "node:path";
import { parse } from "yaml";
import { buildSegments } from "../src/timing";
import type { LessonProps, Scene } from "../src/types";

export const CONTENT_DIR = path.resolve(__dirname, "../../content");

/** content/lessons/<slug>.yaml → Remotion props. Bitta manba: video ham, AI ustoz ham shu fayldan. */
export function lessonProps(slug: string, opts: { fps?: number; heygenVideo?: string } = {}): LessonProps {
  const file = path.join(CONTENT_DIR, "lessons", `${slug}.yaml`);
  const data = parse(readFileSync(file, "utf-8"));
  const scenes: Scene[] = (data.scenes ?? []).map((s: Record<string, unknown>) => ({
    kind: (s.kind as Scene["kind"]) ?? "board",
    duration: Number(s.duration ?? 10),
    text_uz: String(s.text_uz ?? ""),
    text_en: String(s.text_en ?? ""),
    title: s.title as string | undefined,
    lines: s.lines as string[] | undefined,
    dialog: s.dialog as [string, string][] | undefined,
    heygen: Boolean(s.heygen),
    audio: s.audio as string | undefined,
  }));
  return {
    slug: data.slug,
    title: data.title,
    title_en: data.title_en,
    scenes,
    fps: opts.fps ?? 30,
    heygenVideo: opts.heygenVideo,
  };
}

export function lessonSegments(slug: string) {
  return buildSegments(lessonProps(slug).scenes);
}
