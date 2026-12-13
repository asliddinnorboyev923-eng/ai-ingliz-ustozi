"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ErrorList } from "@/components/Feedback";
import Recorder, { type Recording } from "@/components/Recorder";
import { Alert, Score, Topbar } from "@/components/ui";
import { api } from "@/lib/api";
import { useMe } from "@/lib/hooks";
import { STUDENT_LINKS } from "@/lib/nav";
import type { AIError, Quiz } from "@/lib/types";

interface Section {
  id: number;
  order: number;
  skill: "listening" | "reading" | "writing" | "speaking";
  title: string;
  instructions_uz: string;
  time_limit_minutes: number;
  passage: string;
  audio_url: string;
  prompts: string[];
  quiz: Quiz | null;
}

interface AttemptDetail {
  attempt_id: number;
  exam: string;
  finished_at: string | null;
  summary: Record<string, { status: string; score_10: number | null } | number | null>;
  sections: {
    section_id: number;
    skill: string;
    status: string;
    score_10: number | null;
    scores: Record<string, number>;
    feedback_uz: string;
    transcript: string;
    errors: AIError[];
  }[];
}

const SKILL_UZ: Record<string, string> = {
  listening: "Tinglash",
  reading: "O'qish",
  writing: "Yozish",
  speaking: "Gapirish",
};

export default function ExamRunner() {
  const { slug } = useParams<{ slug: string }>();
  const { me } = useMe(["student"]);
  const [attemptId, setAttemptId] = useState<number | null>(null);
  const [sections, setSections] = useState<Section[]>([]);
  const [detail, setDetail] = useState<AttemptDetail | null>(null);
  const [error, setError] = useState("");

  async function start() {
    setError("");
    try {
      const res = await api<{ attempt_id: number; sections: Section[] }>(`exams/${slug}/start`, { method: "POST" });
      setAttemptId(res.attempt_id);
      setSections(res.sections);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    }
  }

  async function refresh(id = attemptId) {
    if (!id) return;
    setDetail(await api<AttemptDetail>(`exams/attempts/${id}`));
  }

  // AI baholayotgan bo'limlar bo'lsa, natijani so'rab turamiz
  useEffect(() => {
    if (!detail || !attemptId) return;
    if (!detail.sections.some((s) => s.status === "processing" || s.status === "pending")) return;
    const t = setTimeout(() => refresh(), 2000);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [detail, attemptId]);

  const resultFor = (id: number) => detail?.sections.find((s) => s.section_id === id);
  const overall = detail?.summary.overall_10 as number | null | undefined;

  return (
    <>
      <Topbar links={STUDENT_LINKS} who={me?.student?.display_name} />
      <main className="container">
        <p>
          <Link href="/imtihon">← Imtihonlar</Link>
        </p>
        <Alert>{error}</Alert>
        {!attemptId ? (
          <div className="card">
            <h1>Sinov imtihoni</h1>
            <p>To&apos;rt bo&apos;lim: tinglash, o&apos;qish, yozish, gapirish. Har birini bir marta topshirasiz.</p>
            <button className="big-btn" onClick={start}>
              Boshlash
            </button>
          </div>
        ) : (
          <>
            {overall !== undefined && overall !== null && (
              <div className="card spread">
                <span className="big">Umumiy natija</span>
                <Score value={overall} />
              </div>
            )}
            {sections.map((s) => (
              <SectionCard
                key={s.id}
                section={s}
                attemptId={attemptId}
                result={resultFor(s.id)}
                onSubmitted={() => refresh()}
              />
            ))}
          </>
        )}
      </main>
    </>
  );
}

function SectionCard({
  section,
  attemptId,
  result,
  onSubmitted,
}: {
  section: Section;
  attemptId: number;
  result?: AttemptDetail["sections"][number];
  onSubmitted: () => void;
}) {
  const [answers, setAnswers] = useState<Record<number, string | number>>({});
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submitted = Boolean(result); // natija qatori faqat topshirilgandan keyin paydo bo'ladi
  const path = `exams/attempts/${attemptId}/sections/${section.id}`;

  async function send(body?: unknown, form?: FormData) {
    setBusy(true);
    setError("");
    try {
      await api(path, form ? { form } : { body });
      onSubmitted();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  function sendRecording(r: Recording) {
    const form = new FormData();
    form.append("audio", r.blob, r.filename);
    form.append("duration_seconds", r.duration.toFixed(1));
    send(undefined, form);
  }

  return (
    <div className="card">
      <div className="spread">
        <h2 style={{ margin: 0 }}>
          {section.order}. {SKILL_UZ[section.skill]} — {section.title}
        </h2>
        <span className="small muted">{section.time_limit_minutes} daqiqa</span>
      </div>
      <p className="muted">{section.instructions_uz}</p>
      {section.audio_url && <audio src={section.audio_url} controls />}
      {section.passage && <p style={{ whiteSpace: "pre-wrap", background: "#f7f8fb", padding: 12 }}>{section.passage}</p>}
      {section.prompts?.map((p, i) => (
        <p key={i}>
          <strong>{p}</strong>
        </p>
      ))}

      {!submitted && section.quiz && (
        <div>
          {section.quiz.questions.map((q, i) => (
            <div key={q.id} style={{ marginBottom: 10 }}>
              <p>
                {i + 1}. {q.prompt}
              </p>
              {q.kind === "choice" ? (
                q.choices.map((c) => (
                  <label key={c.id} className="field-inline">
                    <input
                      type="radio"
                      name={`s${section.id}q${q.id}`}
                      checked={answers[q.id] === c.id}
                      onChange={() => setAnswers((a) => ({ ...a, [q.id]: c.id }))}
                    />
                    {c.text}
                  </label>
                ))
              ) : (
                <input
                  aria-label={`${i + 1}-savol`}
                  value={(answers[q.id] as string) ?? ""}
                  onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))}
                />
              )}
            </div>
          ))}
          <button disabled={busy} onClick={() => send({ answers })}>
            Topshirish
          </button>
        </div>
      )}

      {!submitted && section.skill === "writing" && (
        <div>
          <textarea aria-label="Insho" value={text} onChange={(e) => setText(e.target.value)} />
          <p className="small muted">{text.trim().split(/\s+/).filter(Boolean).length} so&apos;z</p>
          <button disabled={busy || text.trim().length < 20} onClick={() => send({ text })}>
            Topshirish
          </button>
        </div>
      )}

      {!submitted && section.skill === "speaking" && (
        <Recorder maxSeconds={120} disabled={busy} onDone={sendRecording} onError={setError} />
      )}

      <Alert>{error}</Alert>
      {(result?.status === "processing" || result?.status === "pending") && <p className="muted">AI baholayapti...</p>}
      {result?.status === "failed" && <Alert>Baholab bo&apos;lmadi: {result.feedback_uz}</Alert>}
      {result?.status === "done" && (
        <div>
          <Score value={result.score_10} label="Baho" />{" "}
          {Object.entries(result.scores || {}).map(([k, v]) => (
            <Score key={k} value={v} label={k} />
          ))}
          {result.transcript && <p className="small muted">Eshitildi: “{result.transcript}”</p>}
          {result.feedback_uz && <p>{result.feedback_uz}</p>}
          <ErrorList errors={result.errors || []} />
        </div>
      )}
    </div>
  );
}
