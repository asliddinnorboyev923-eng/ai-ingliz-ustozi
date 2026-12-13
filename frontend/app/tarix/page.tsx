"use client";

import { Alert, Loading, Score, Topbar } from "@/components/ui";
import { useApi, useMe } from "@/lib/hooks";
import { STUDENT_LINKS } from "@/lib/nav";
import type { SpeakingAttempt, WritingSubmission } from "@/lib/types";

interface History {
  speaking: SpeakingAttempt[];
  writing: WritingSubmission[];
  quizzes: { id: number; score: number; max_score: number; score_10: number; created_at: string }[];
}

const day = (iso: string) => new Date(iso).toLocaleDateString("uz-UZ");

export default function HistoryPage() {
  const { me } = useMe(["student"]);
  const { data, error, loading } = useApi<History>(me ? "me/history" : null);
  return (
    <>
      <Topbar links={STUDENT_LINKS} who={me?.student?.display_name} />
      <main className="container">
        <h1>Natijalarim</h1>
        <Alert>{error}</Alert>
        {loading && <Loading />}
        {data && (
          <div className="grid">
            <div className="card">
              <h2>Gapirish</h2>
              {data.speaking.length === 0 && <p className="muted">Hali yo&apos;q</p>}
              {data.speaking.map((a) => (
                <div key={a.id} className="spread small">
                  <span>{day(a.created_at)} — “{a.transcript.slice(0, 40)}”</span>
                  <Score value={a.teacher_score ?? a.overall} />
                </div>
              ))}
            </div>
            <div className="card">
              <h2>Yozish</h2>
              {data.writing.length === 0 && <p className="muted">Hali yo&apos;q</p>}
              {data.writing.map((w) => (
                <div key={w.id} className="spread small">
                  <span>{day(w.created_at)} — {w.text.slice(0, 40)}</span>
                  <Score value={w.teacher_score ?? w.overall} />
                </div>
              ))}
            </div>
            <div className="card">
              <h2>Testlar</h2>
              {data.quizzes.length === 0 && <p className="muted">Hali yo&apos;q</p>}
              {data.quizzes.map((q) => (
                <div key={q.id} className="spread small">
                  <span>{day(q.created_at)}</span>
                  <span>
                    {q.score}/{q.max_score}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </>
  );
}
