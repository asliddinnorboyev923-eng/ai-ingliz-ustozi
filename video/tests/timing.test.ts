import { readdirSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { CONTENT_DIR, lessonProps, lessonSegments } from "../scripts/lesson-props";
import { toFrames, totalSeconds } from "../src/timing";

const slugs = readdirSync(path.join(CONTENT_DIR, "lessons")).map((f) => f.replace(/\.yaml$/, ""));

describe("YAML → video", () => {
  it.each(slugs)("%s: sahnalar uzluksiz va oxirgi segment umumiy davomiylikka teng", (slug) => {
    const props = lessonProps(slug);
    const segs = lessonSegments(slug);
    expect(segs.length).toBe(props.scenes.length);
    segs.forEach((s, i) => {
      if (i > 0) expect(s.start_seconds).toBe(segs[i - 1].end_seconds);
    });
    expect(segs[segs.length - 1].end_seconds).toBe(totalSeconds(props.scenes));
  });

  it("a-01 davomiyligi backend bilan bir xil (133 soniya)", () => {
    expect(totalSeconds(lessonProps("a-01").scenes)).toBe(133);
    expect(toFrames(133, 30)).toBe(3990);
  });
});
