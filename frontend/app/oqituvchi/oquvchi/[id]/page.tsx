"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { HighlightedText } from "@/components/Feedback";
import { Alert, Loading, Score, Topbar } from "@/components/ui";
import { api } from "@/lib/api";
import { minutesLeft, personaName } from "@/lib/format";
import { useApi, useMe } from "@/lib/hooks";
import { TEACHER_LINKS } from "@/lib/nav";
import type { Limits, SpeakingAttempt, StudentRow, WeakTopic, WritingSubmission } from "@/lib/types";

interface Detail extends StudentRow {
  classroom_id: number;
  weak_topics: WeakTopic[];
  limits: Limits;
  limit_overrides: {
    daily_speaking_seconds: number | null;
    daily_writing_texts: number | null;
    daily_tutor_questions: number | null;
  };
  speaking: SpeakingAttempt[];
  writing: WritingSubmission[];
  quizzes: { id: number; score: number; max_score: number; created_at: string }[];
  questions: { id: number; question: string; verdict: string; answer: string; created_at: string }[];
}

const day = (iso: string) => new Date(iso).toLocaleDateString("uz-UZ");

export default function StudentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { me } = useMe(["teacher", "school_admin", "admin"]);
  const { data, setData, error, loading, reload } = useApi<Detail>(me ? `teacher/students/${id}` : null);
  const [notice, setNotice] = useState("");
  const [actionError, setActionError] = useState("");

  async function action<T>(fn: () => Promise<T>, ok: (r: T) => string) {
    setActionError("");
    setNotice("");
    try {
      setNotice(ok(await fn()));
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Xatolik");
    }
  }

  const resetPin = () =>
    action(
      () => api<{ pin: string }>(`teacher/students/${id}/reset-pin`, { method: "POST" }),
      (r) => `Yangi PIN: ${r.pin}. O'quvchiga ayting — eski PIN endi ishlamaydi.`,
    );

  const parentLink = () =>
    action(
      () => api<{ telegram_url: string; consent_url: string }>(`teacher/students/${id}/parent-link`, { method: "POST" }),
      (r) => `Ota-onaga yuboring. Rozilik: ${r.consent_url} · Telegram hisobot: ${r.telegram_url}`,
    );

  async function saveLimits(form: HTMLFormElement) {
    const fd = new FormData(form);
    const body: Record<string, number | null> = {};
    const minutes = String(fd.get("speaking") ?? "").trim();
    body.daily_speaking_seconds = minutes === "" ? null : Number(minutes) * 60;
    for (const [field, key] of [
      ["daily_writing_texts", "writing"],
      ["daily_tutor_questions", "questions"],
    ]) {
      const v = String(fd.get(key) ?? "").trim();
      body[field] = v === "" ? null : Number(v);
    }
    await action(
      async () => {
        const d = await api<Detail>(`teacher/students/${id}`, { method: "PATCH", body });
        setData(d);
        return d;
      },
      () => "Limitlar saqlandi.",
    );
  }

  return (
    <>
      <Topbar links={TEACHER_LINKS} who={me?.first_name || me?.username} />
      <main className="container">
        <Alert>{error}</Alert>
        {loading && !data && <Loading />}
        {data && (
          <>
            {data.classroom_id && (
              <p>
                <Link href={`/oqituvchi/sinf/${data.classroom_id}`}>← Sinf</Link>
              </p>
            )}
            <div className="spread">
              <div>
                <h1 style={{ margin: 0 }}>{data.display_name}</h1>
                <span className="muted">
                  Ustoz xarakteri: {personaName(data.persona)} · Rozilik:{" "}
                  {data.has_ai_consent ? "bor" : "yo'q"}
                </span>
              </div>
              <div className="row">
                <button className="secondary" onClick={resetPin}>
                  PIN&apos;ni yangilash
                </button>
                <button onClick={parentLink}>Ota-ona havolasi</button>
              </div>
            </div>
            <Alert kind="success">{notice}</Alert>
            <Alert>{actionError}</Alert>

            <div className="grid">
              <div className="card">
                <h3>Zaif mavzular</h3>
                {data.weak_topics.length === 0 && <p className="small muted">Hali ma&apos;lumot yo&apos;q</p>}
                <ul>
                  {data.weak_topics.map((t) => (
                    <li key={t.topic}>
                      {t.name_uz} — {t.errors} ta xato
                    </li>
                  ))}
                </ul>
              </div>
              <form
                className="card"
                onSubmit={(e) => {
                  e.preventDefault();
                  saveLimits(e.currentTarget);
                }}
              >
                <h3>Kunlik limit (bo&apos;sh = standart)</h3>
                <p className="small muted">
                  Bugun: gapirish {minutesLeft(data.limits.speaking.left_seconds)}, yozma {data.limits.writing.left},
                  savol {data.limits.questions.left} qoldi
                </p>
                <label>Gapirish, daqiqa</label>
                <input
                  name="speaking"
                  type="number"
                  min={0}
                  defaultValue={
                    data.limit_overrides.daily_speaking_seconds !== null
                      ? Math.round(data.limit_overrides.daily_speaking_seconds / 60)
                      : ""
                  }
                />
                <label>Yozma matnlar</label>
                <input name="writing" type="number" min={0} defaultValue={data.limit_overrides.daily_writing_texts ?? ""} />
                <label>Ustozga savollar</label>
                <input
                  name="questions"
                  type="number"
                  min={0}
                  defaultValue={data.limit_overrides.daily_tutor_questions ?? ""}
                />
                <p>
                  <button>Saqlash</button>
                </p>
              </form>
            </div>

            <h2>Yozma ishlar</h2>
            {data.writing.length === 0 && <p className="muted">Hali yo&apos;q</p>}
            {data.writing.map((w) => (
              <div key={w.id} className="card">
                <div className="spread small muted">
                  <span>{day(w.created_at)}</span>
                  <span>
                    AI: <Score value={w.overall} /> {w.teacher_score !== null && <>· Siz: <Score value={w.teacher_score} /></>}
                  </span>
                </div>
                <HighlightedText text={w.text} errors={w.errors} />
                <ReviewForm kind="writing" id={w.id} current={w.teacher_score} onSaved={reload} />
              </div>
            ))}

            <h2>Gapirish</h2>
            {data.speaking.length === 0 && <p className="muted">Hali yo&apos;q</p>}
            {data.speaking.map((s) => (
              <div key={s.id} className="card">
                <div className="spread small muted">
                  <span>{day(s.created_at)}</span>
                  <span>
                    AI: <Score value={s.overall} /> {s.teacher_score !== null && <>· Siz: <Score value={s.teacher_score} /></>}
                  </span>
                </div>
                <p>“{s.transcript}”</p>
                <ReviewForm kind="speaking" id={s.id} current={s.teacher_score} onSaved={reload} />
              </div>
            ))}

            <h2>Ustozga savollar</h2>
            {data.questions.length === 0 && <p className="muted">Hali yo&apos;q</p>}
            <ul>
              {data.questions.map((q) => (
                <li key={q.id}>
                  {q.question}{" "}
                  <span className={`badge ${q.verdict === "in_scope" ? "good" : q.verdict === "inappropriate" ? "low" : "ok"}`}>
                    {q.verdict === "in_scope" ? "mavzuda" : q.verdict === "inappropriate" ? "nomaqbul" : "mavzudan tashqari"}
                  </span>
                </li>
              ))}
            </ul>
          </>
        )}
      </main>
    </>
  );
}

function ReviewForm({
  kind,
  id,
  current,
  onSaved,
}: {
  kind: "writing" | "speaking";
  id: number;
  current: number | null;
  onSaved: () => void;
}) {
  const [score, setScore] = useState(current?.toString() ?? "");
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  return (
    <form
      className="row"
      onSubmit={async (e) => {
        e.preventDefault();
        setError("");
        try {
          await api(`teacher/review/${kind}/${id}`, { body: { teacher_score: Number(score), teacher_comment: comment } });
          onSaved();
        } catch (err) {
          setError(err instanceof Error ? err.message : "Xatolik");
        }
      }}
    >
      <input
        aria-label="Sizning bahoyingiz"
        type="number"
        min={0}
        max={10}
        step={0.5}
        placeholder="0–10"
        value={score}
        onChange={(e) => setScore(e.target.value)}
        style={{ maxWidth: 100 }}
      />
      <input
        aria-label="Izoh"
        placeholder="Izoh (ixtiyoriy)"
        value={comment}
        onChange={(e) => setComment(e.target.value)}
        style={{ maxWidth: 320 }}
      />
      <button className="secondary" disabled={score === ""}>
        Bahoni tuzatish
      </button>
      {error && <span className="small" style={{ color: "var(--low)" }}>{error}</span>}
    </form>
  );
}
