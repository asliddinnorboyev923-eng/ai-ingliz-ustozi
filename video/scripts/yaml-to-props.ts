/**
 * Ishlatish: npm run props -- a-01 [a-02 ...]   (yoki --all)
 * Natija: props/<slug>.json (Remotion uchun) va props/<slug>.segments.json (tekshirish uchun).
 */
import { mkdirSync, readdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { CONTENT_DIR, lessonProps, lessonSegments } from "./lesson-props";

const outDir = path.resolve(__dirname, "../props");
mkdirSync(outDir, { recursive: true });

let slugs = process.argv.slice(2);
if (slugs.includes("--all") || slugs.length === 0) {
  slugs = readdirSync(path.join(CONTENT_DIR, "lessons"))
    .filter((f) => f.endsWith(".yaml"))
    .map((f) => f.replace(/\.yaml$/, ""));
}

for (const slug of slugs) {
  const props = lessonProps(slug, { heygenVideo: process.env.HEYGEN_VIDEO_URL || undefined });
  writeFileSync(path.join(outDir, `${slug}.json`), JSON.stringify(props, null, 2));
  writeFileSync(path.join(outDir, `${slug}.segments.json`), JSON.stringify(lessonSegments(slug), null, 2));
  const total = props.scenes.reduce((s, sc) => s + sc.duration, 0);
  console.log(`${slug}: ${props.scenes.length} sahna, ${total} soniya`);
}
