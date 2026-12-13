/**
 * Darsni MP4 ga render qilish: npm run render -- a-01
 * Birinchi marta Remotion headless Chrome yuklab oladi (internet kerak).
 * Natija: out/<slug>.mp4 → S3/MinIO ga yuklang va Lesson.video_url ga yozing.
 */
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";
import { mkdirSync } from "node:fs";
import path from "node:path";
import { lessonProps } from "./lesson-props";

async function main() {
  const slug = process.argv[2];
  if (!slug) throw new Error("Dars slug'ini bering: npm run render -- a-01");
  const inputProps = lessonProps(slug, { heygenVideo: process.env.HEYGEN_VIDEO_URL || undefined });
  const serveUrl = await bundle({ entryPoint: path.resolve(__dirname, "../src/index.ts") });
  const composition = await selectComposition({ serveUrl, id: "Lesson", inputProps });
  const outDir = path.resolve(__dirname, "../out");
  mkdirSync(outDir, { recursive: true });
  const outputLocation = path.join(outDir, `${slug}.mp4`);
  await renderMedia({ composition, serveUrl, codec: "h264", outputLocation, inputProps });
  console.log(`Tayyor: ${outputLocation}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
