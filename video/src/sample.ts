import type { LessonProps } from "./types";

/** Studio'da ochilganda ko'rinadigan namuna. Haqiqiy darslar: npm run props -- a-01 */
export const sampleLesson: LessonProps = {
  slug: "sample",
  title: "Salomlashish",
  title_en: "Hello!",
  fps: 30,
  scenes: [
    { kind: "intro", duration: 4, heygen: true, text_uz: "Salom! Bugun salomlashishni o'rganamiz.", text_en: "Hello!" },
    {
      kind: "board",
      duration: 6,
      title: "Hello! Hi!",
      text_uz: "Uchrashganda Hello yoki Hi deymiz.",
      text_en: "Hello! Hi!",
      lines: ["Hello!", "Hi!", "Good morning!"],
    },
    {
      kind: "example",
      duration: 6,
      title: "Dialog",
      text_uz: "Ikki o'quvchi tanishmoqda.",
      text_en: "",
      dialog: [
        ["Ali", "Hello! I'm Ali."],
        ["Laylo", "Hi, Ali! I'm Laylo."],
      ],
    },
    { kind: "outro", duration: 3, text_uz: "Barakalla!", text_en: "Well done!" },
  ],
};
