"use client";

import Link from "next/link";
import { Alert, Loading, Topbar } from "@/components/ui";
import { useApi, useMe } from "@/lib/hooks";
import { STUDENT_LINKS } from "@/lib/nav";

interface ExamItem {
  slug: string;
  title: string;
  sections: number;
  attempts: { id: number; started_at: string; finished_at: string | null; summary: { overall_10: number | null } }[];
}

export default function ExamsPage() {
  const { me } = useMe(["student"]);
  const { data, error, loading } = useApi<ExamItem[]>(me ? "exams" : null);
  return (
    <>
      <Topbar links={STUDENT_LINKS} who={me?.student?.display_name} />
      <main className="container">
        <h1>Sinov imtihoni (Multilevel formatida)</h1>
        <p className="muted">
          10–11-sinflar uchun: tinglash, o&apos;qish, yozish va gapirish. Bu rasmiy imtihon emas — mashq.
        </p>
        <Alert>{error}</Alert>
        {loading && <Loading />}
        {data && data.length === 0 && <p className="muted">Sizning sinfingiz uchun hozircha sinov imtihoni yo&apos;q.</p>}
        <div className="grid">
          {data?.map((e) => (
            <div key={e.slug} className="card">
              <h3>{e.title}</h3>
              <p className="small muted">{e.sections} bo&apos;lim</p>
              {e.attempts.map((a) => (
                <p key={a.id} className="small">
                  {new Date(a.started_at).toLocaleDateString("uz-UZ")}:{" "}
                  {a.summary.overall_10 !== null ? `${a.summary.overall_10}/10` : "tugallanmagan"}
                </p>
              ))}
              <Link className="btn" href={`/imtihon/${e.slug}`}>
                Boshlash
              </Link>
            </div>
          ))}
        </div>
      </main>
    </>
  );
}
