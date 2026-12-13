"use client";

import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { countSentences } from "@/lib/format";
import { usePoll } from "@/lib/hooks";
import type { Limits, WritingSubmission, WritingTask } from "@/lib/types";
import { ErrorList, HighlightedText, PersonaBubble, ScoreList } from "./Feedback";
import { Alert } from "./ui";

/** Yozish mashqi: matn → xatolar belgilanadi, to'g'ri variant va ustoz izohi. */
export default function WritingPractice({ task, onLimits }: { task: WritingTask; onLimits: (l: Limits) => void }) {
  const [text, setText] = useState("");
  const [subId, setSubId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { data: sub, error: pollError } = usePoll<WritingSubmission>(subId ? `writing/submissions/${subId}` : null);
  const sentences = countSentences(text);

  useEffect(() => {
    if (sub?.status === "done") api<Limits>("me/limits").then(onLimits).catch(() => undefined);
  }, [sub?.status, onLimits]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api<WritingSubmission>(`writing/tasks/${task.id}/submit`, { body: { text } });
      setSubId(res.id);
    } catch (err) {
      if (err instanceof ApiError && err.data.limits) onLimits(err.data.limits as Limits);
      setError(err instanceof Error ? err.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  const waiting = subId && (!sub || sub.status === "pending" || sub.status === "processing");

  return (
    <div className="card">
      <p>
        <strong>{task.prompt_uz}</strong>
      </p>
      {task.prompt_en && <p className="muted">{task.prompt_en}</p>}
      {!subId || sub?.status === "failed" ? (
        <form onSubmit={submit}>
          <textarea
            aria-label="Matn"
            value={text}
            onChange={(e) => setText(e.target.value.slice(0, 1500))}
            placeholder="Inglizcha yozing..."
          />
          <p className="small muted">
            Gaplar: {sentences} (kerak: {task.min_sentences}–{task.max_sentences})
          </p>
          <Alert>{error || (sub?.status === "failed" ? sub.error_message || "Tekshirib bo'lmadi." : "")}</Alert>
          <button disabled={busy || sentences < 1 || sentences > task.max_sentences}>Tekshirish</button>
        </form>
      ) : null}
      <Alert>{pollError}</Alert>
      {waiting && <p className="muted">Ustoz o&apos;qiyapti...</p>}
      {sub?.status === "done" && (
        <div>
          <HighlightedText text={sub.text} errors={sub.errors} />
          <ScoreList scores={sub.scores} overall={sub.overall} />
          <PersonaBubble persona={sub.persona} text={sub.feedback_text} />
          <ErrorList errors={sub.errors} />
          {sub.corrected_text && sub.corrected_text !== sub.text && (
            <div className="alert success">
              <strong>To&apos;g&apos;ri variant:</strong> {sub.corrected_text}
            </div>
          )}
          <button
            className="secondary"
            onClick={() => {
              setSubId(null);
              setText("");
            }}
          >
            Yangi matn yozish
          </button>
        </div>
      )}
    </div>
  );
}
