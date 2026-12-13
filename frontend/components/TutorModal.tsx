"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { formatSeconds } from "@/lib/format";
import type { Limits } from "@/lib/types";
import { Alert } from "./ui";

interface AskResult {
  id: number;
  verdict: string;
  allowed: boolean;
  answer: string;
  limits: Limits;
}

/** "Ustozdan so'rash": video to'xtagan daqiqa bo'yicha bitta savol (erkin chat emas). */
export default function TutorModal({
  slug,
  second,
  onClose,
  onLimits,
}: {
  slug: string;
  second: number;
  onClose: () => void;
  onLimits: (l: Limits) => void;
}) {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<AskResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api<AskResult>(`lessons/${slug}/ask`, { body: { question, video_second: second } });
      setResult(res);
      onLimits(res.limits);
    } catch (err) {
      if (err instanceof ApiError && err.data.limits) onLimits(err.data.limits as Limits);
      setError(err instanceof Error ? err.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-back" role="dialog" aria-modal="true" aria-label="Ustozdan so'rash">
      <div className="modal">
        <div className="spread">
          <h2 style={{ margin: 0 }}>Ustozdan so&apos;rash</h2>
          <button className="secondary" onClick={onClose} aria-label="Yopish">
            ✕
          </button>
        </div>
        <p className="small muted">Video {formatSeconds(second)} da to&apos;xtadi. Shu joy haqida so&apos;rang.</p>
        {!result ? (
          <form onSubmit={ask}>
            <textarea
              aria-label="Savol"
              value={question}
              onChange={(e) => setQuestion(e.target.value.slice(0, 300))}
              placeholder="Masalan: Nega 'He is' deyiladi, 'He are' emas?"
              style={{ minHeight: 90 }}
              autoFocus
            />
            <div className="spread small muted">
              <span>{question.length}/300</span>
            </div>
            <Alert>{error}</Alert>
            <button disabled={busy || question.trim().length < 2}>{busy ? "Ustoz o'ylayapti..." : "So'rash"}</button>
          </form>
        ) : (
          <div>
            <p>
              <strong>Savol:</strong> {question}
            </p>
            <div className={`alert ${result.allowed ? "info" : "warn"}`}>{result.answer}</div>
            <div className="row">
              <button
                onClick={() => {
                  setResult(null);
                  setQuestion("");
                }}
                className="secondary"
              >
                Yana savol
              </button>
              <button onClick={onClose}>Videoga qaytish</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
