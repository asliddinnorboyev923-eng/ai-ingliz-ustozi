import { describe, expect, it } from "vitest";
import { countSentences, formatSeconds, highlightPieces, scoreColor, segmentAt, uzs } from "@/lib/format";
import type { AIError, Segment } from "@/lib/types";

const err = (start: number, end: number, correction = "x"): AIError => ({
  original: "",
  correction,
  type: "grammar",
  topic: "to-be",
  explanation_uz: "",
  start,
  end,
});

describe("highlightPieces", () => {
  it("xato joylarini belgilaydi", () => {
    const text = "I is Aziz. He are tall.";
    const pieces = highlightPieces(text, [err(14, 17, "is"), err(0, 4, "I am")]);
    expect(pieces.map((p) => p.text).join("")).toBe(text);
    expect(pieces.filter((p) => p.error).map((p) => p.text)).toEqual(["I is", "are"]);
  });

  it("topilmagan va ustma-ust xatolarni o'tkazib yuboradi", () => {
    const pieces = highlightPieces("hello world", [err(-1, -1), err(0, 5), err(3, 8)]);
    expect(pieces).toEqual([{ text: "hello", error: err(0, 5) }, { text: " world" }]);
  });
});

describe("yordamchilar", () => {
  it("vaqtni formatlaydi", () => {
    expect(formatSeconds(0)).toBe("0:00");
    expect(formatSeconds(75)).toBe("1:15");
  });

  it("gaplarni sanaydi", () => {
    expect(countSentences("I am Ali. I am 11! Are you?")).toBe(3);
    expect(countSentences("...")).toBe(0);
  });

  it("ball rangi", () => {
    expect(scoreColor(9)).toBe("good");
    expect(scoreColor(6)).toBe("ok");
    expect(scoreColor(2)).toBe("low");
    expect(scoreColor(null)).toBe("none");
  });

  it("so'm formati", () => {
    expect(uzs(1185000)).toBe("1 185 000 so'm");
  });

  it("sahnani vaqt bo'yicha topadi", () => {
    const segs: Segment[] = [
      { order: 1, kind: "intro", start_seconds: 0, end_seconds: 10, text_uz: "a", text_en: "A" },
      { order: 2, kind: "board", start_seconds: 10, end_seconds: 30, text_uz: "b", text_en: "B" },
    ];
    expect(segmentAt(segs, 5)?.text_en).toBe("A");
    expect(segmentAt(segs, 12)?.text_en).toBe("B");
    expect(segmentAt(segs, 99)?.text_en).toBe("B");
  });
});
