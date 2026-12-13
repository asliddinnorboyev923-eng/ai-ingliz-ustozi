import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { isAnswered } from "@/components/QuizForm";
import { HighlightedText, ScoreList } from "@/components/Feedback";
import type { Question } from "@/lib/types";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), replace: vi.fn() }) }));

afterEach(cleanup);

const q = (kind: Question["kind"], data: Question["data"] = {}): Question => ({
  id: 1,
  order: 1,
  kind,
  prompt: "?",
  prompt_uz: "",
  image_url: "",
  choices: [],
  data,
});

describe("isAnswered", () => {
  it("moslashtirish savolida hamma juftlik kerak", () => {
    const m = q("match", { left: ["cat", "dog"], right: ["it", "kuchuk"] });
    expect(isAnswered(m, { cat: "mushuk" })).toBe(false);
    expect(isAnswered(m, { cat: "mushuk", dog: "kuchuk" })).toBe(true);
  });
  it("bo'sh javob — javobsiz", () => {
    expect(isAnswered(q("fill"), "")).toBe(false);
    expect(isAnswered(q("choice"), 3)).toBe(true);
  });
});

describe("Feedback", () => {
  it("xatoni belgilab ko'rsatadi", () => {
    render(
      <HighlightedText
        text="I is Aziz."
        errors={[{ original: "I is", correction: "I am", type: "g", topic: "to-be", explanation_uz: "am", start: 0, end: 4 }]}
      />,
    );
    const mark = screen.getByText("I is");
    expect(mark.tagName).toBe("MARK");
    expect(mark.getAttribute("title")).toContain("I am");
  });

  it("mezonlar nomini o'zbekcha chiqaradi", () => {
    render(<ScoreList scores={{ grammar: 6, task: 9 }} overall={7.5} />);
    expect(screen.getByText("Grammatika: 6/10")).toBeTruthy();
    expect(screen.getByText("Umumiy: 7.5/10")).toBeTruthy();
  });
});

describe("StudentLogin", () => {
  it("sinf kodi bo'yicha ro'yxatni ochadi", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          classroom: { grade: 5, letter: "A", group: "A", school: "Demo" },
          students: [{ id: 7, display_name: "Aziz" }],
        }),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    const { default: StudentLogin } = await import("@/components/StudentLogin");
    render(<StudentLogin />);
    fireEvent.change(screen.getByLabelText("Sinf kodi"), { target: { value: "dema5a" } });
    fireEvent.click(screen.getByText("Davom etish"));
    expect(await screen.findByText("Aziz")).toBeTruthy();
    expect(fetchMock.mock.calls[0][0]).toBe("/api/classrooms/DEMA5A/students");
    fireEvent.click(screen.getByText("Aziz"));
    expect(screen.getByText("Salom, Aziz!")).toBeTruthy();
    vi.unstubAllGlobals();
  });
});
