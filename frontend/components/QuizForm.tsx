"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { Question, Quiz, QuizResult } from "@/lib/types";
import { Alert, Score } from "./ui";

type Answer = number | string | Record<string, string>;

export function isAnswered(q: Question, a: Answer | undefined): boolean {
  if (a === undefined || a === "") return false;
  if (q.kind === "match") {
    const left = q.data.left ?? [];
    return typeof a === "object" && left.every((l) => Boolean((a as Record<string, string>)[l]));
  }
  return true;
}

/** Mini test: AI'siz, darhol tekshiriladi. Noto'g'ri javobda izoh ko'rsatiladi. */
export default function QuizForm({ quiz, onDone }: { quiz: Quiz; onDone?: (r: QuizResult) => void }) {
  const [answers, setAnswers] = useState<Record<number, Answer>>({});
  const [result, setResult] = useState<QuizResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const all = quiz.questions.every((q) => isAnswered(q, answers[q.id]));

  function set(qid: number, a: Answer) {
    setAnswers((prev) => ({ ...prev, [qid]: a }));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api<QuizResult>(`quizzes/${quiz.slug}/submit`, { body: { answers } });
      setResult(res);
      onDone?.(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  const byId = new Map(result?.answers.map((a) => [a.question, a]));

  return (
    <form onSubmit={submit}>
      {quiz.questions.map((q, i) => {
        const r = byId.get(q.id);
        return (
          <div key={q.id} className="card">
            <p>
              <strong>{i + 1}.</strong> {q.prompt}
              {q.prompt_uz && <span className="muted small"> — {q.prompt_uz}</span>}
            </p>
            {q.kind === "choice" && (
              <div>
                {q.choices.map((c) => (
                  <label key={c.id} className="field-inline">
                    <input
                      type="radio"
                      name={`q${q.id}`}
                      checked={answers[q.id] === c.id}
                      onChange={() => set(q.id, c.id)}
                      disabled={Boolean(result)}
                    />
                    {c.text}
                  </label>
                ))}
              </div>
            )}
            {q.kind === "fill" && (
              <input
                aria-label={`${i + 1}-savol javobi`}
                value={(answers[q.id] as string) ?? ""}
                onChange={(e) => set(q.id, e.target.value)}
                disabled={Boolean(result)}
              />
            )}
            {q.kind === "match" && (
              <div>
                {(q.data.left ?? []).map((left) => {
                  const current = (answers[q.id] as Record<string, string>) ?? {};
                  return (
                    <div key={left} className="row" style={{ marginBottom: 6 }}>
                      <span style={{ minWidth: 120 }}>{left}</span>
                      <select
                        aria-label={left}
                        value={current[left] ?? ""}
                        onChange={(e) => set(q.id, { ...current, [left]: e.target.value })}
                        disabled={Boolean(result)}
                        style={{ maxWidth: 220 }}
                      >
                        <option value="">— tanlang —</option>
                        {(q.data.right ?? []).map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    </div>
                  );
                })}
              </div>
            )}
            {r && (
              <div className={`alert ${r.correct ? "success" : "error"}`}>
                {r.correct ? "To'g'ri! ✓" : `To'g'ri javob: ${formatAnswer(r.correct_answer)}`}
                {!r.correct && r.explanation_uz && <div className="small">{r.explanation_uz}</div>}
              </div>
            )}
          </div>
        );
      })}
      <Alert>{error}</Alert>
      {result ? (
        <div className="card spread">
          <span className="big">
            {result.score} / {result.max_score}
          </span>
          <Score value={result.score_10} label="Baho" />
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setResult(null);
              setAnswers({});
            }}
          >
            Qayta ishlash
          </button>
        </div>
      ) : (
        <button disabled={busy || !all}>Tekshirish</button>
      )}
    </form>
  );
}

function formatAnswer(a: unknown): string {
  if (a === null || a === undefined) return "—";
  if (typeof a === "object")
    return Object.entries(a as Record<string, string>)
      .map(([k, v]) => `${k} → ${v}`)
      .join(", ");
  return String(a);
}
