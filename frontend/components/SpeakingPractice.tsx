"use client";

import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { usePoll } from "@/lib/hooks";
import type { Limits, SpeakingAttempt, SpeakingTask } from "@/lib/types";
import { ErrorList, PersonaBubble, ScoreList } from "./Feedback";
import Recorder, { type Recording } from "./Recorder";
import { Alert } from "./ui";

/** Gapirish mashqi: mikrofondan 30 soniyagacha yozish → AI baho va ustoz javobi. */
export default function SpeakingPractice({ task, onLimits }: { task: SpeakingTask; onLimits: (l: Limits) => void }) {
  const [error, setError] = useState("");
  const [attemptId, setAttemptId] = useState<number | null>(null);
  const { data: attempt, error: pollError } = usePoll<SpeakingAttempt>(
    attemptId ? `speaking/attempts/${attemptId}` : null,
  );
  const maxSeconds = Math.min(task.max_seconds || 30, 30);

  useEffect(() => {
    if (attempt?.status === "done") api<Limits>("me/limits").then(onLimits).catch(() => undefined);
  }, [attempt?.status, onLimits]);

  async function upload(r: Recording) {
    setAttemptId(null);
    const form = new FormData();
    form.append("audio", r.blob, r.filename);
    form.append("duration_seconds", r.duration.toFixed(1));
    try {
      const res = await api<SpeakingAttempt>(`speaking/tasks/${task.id}/submit`, { form });
      setAttemptId(res.id);
    } catch (err) {
      if (err instanceof ApiError && err.data.limits) onLimits(err.data.limits as Limits);
      setError(err instanceof Error ? err.message : "Xatolik");
    }
  }

  const waiting = Boolean(attemptId) && (!attempt || attempt.status === "pending" || attempt.status === "processing");

  return (
    <div className="card">
      <p>
        <strong>{task.prompt_uz}</strong>
      </p>
      {task.prompt_en && <p className="big">{task.prompt_en}</p>}
      {task.expected_texts.length > 0 && <p className="muted">Ayting: “{task.expected_texts[0]}”</p>}
      <Recorder maxSeconds={maxSeconds} disabled={waiting} onDone={upload} onError={setError} />
      <Alert>{error || pollError}</Alert>
      {waiting && <p className="muted">Ustoz tinglayapti...</p>}
      {attempt?.status === "failed" && (
        <Alert>{attempt.error_message || "Baholab bo'lmadi. Qayta urinib ko'ring."}</Alert>
      )}
      {attempt?.status === "done" && (
        <div>
          <p className="small muted">Eshitildi: “{attempt.transcript}”</p>
          <ScoreList scores={attempt.scores} overall={attempt.overall} />
          <PersonaBubble persona={attempt.persona} text={attempt.feedback_text} audioUrl={attempt.feedback_audio_url} />
          <ErrorList errors={attempt.errors} />
        </div>
      )}
    </div>
  );
}
