"use client";

import Link from "next/link";
import { ConsentNotice, LimitsBar } from "@/components/student";
import { Alert, Loading, ProgressBar, Topbar } from "@/components/ui";
import { formatSeconds, personaName } from "@/lib/format";
import { STUDENT_LINKS } from "@/lib/nav";
import { useApi, useMe } from "@/lib/hooks";
import type { LessonListItem } from "@/lib/types";

export default function LessonsPage() {
  const { me, error: meError } = useMe(["student"]);
  const { data: lessons, error, loading } = useApi<LessonListItem[]>(me ? "lessons" : null);
  const s = me?.student;

  return (
    <>
      <Topbar links={STUDENT_LINKS} who={s?.display_name} />
      <main className="container">
        <Alert>{meError || error}</Alert>
        {s && (
          <div className="card spread">
            <div>
              <h1 style={{ margin: 0 }}>Salom, {s.display_name.split(" ")[0]}!</h1>
              <span className="muted">
                {s.grade}-sinf · Ustozing: <Link href="/xarakter">{personaName(s.persona)}</Link>
              </span>
            </div>
            <LimitsBar limits={me?.limits} />
          </div>
        )}
        {s && !s.has_ai_consent && <ConsentNotice />}
        <h2>Darslar</h2>
        {loading && <Loading />}
        {lessons && lessons.length === 0 && <p className="muted">Hozircha darslar yo&apos;q.</p>}
        <div className="grid">
          {lessons?.map((l) => (
            <Link key={l.slug} href={`/darslar/${l.slug}`} className="card" style={{ color: "inherit" }}>
              <div className="small muted">
                {l.order}-dars · {l.module}
              </div>
              <h3 style={{ margin: "0.3rem 0" }}>{l.title}</h3>
              <div className="small muted">
                {l.title_en} · {formatSeconds(l.duration_seconds)}
              </div>
              <div style={{ marginTop: 8 }}>
                <ProgressBar percent={l.progress?.watched_percent ?? 0} />
              </div>
              {l.progress?.completed && <span className="badge good">Ko&apos;rildi ✓</span>}
            </Link>
          ))}
        </div>
      </main>
    </>
  );
}
