"use client";

import Link from "next/link";
import { Alert, Loading, Topbar } from "@/components/ui";
import { useApi, useMe } from "@/lib/hooks";
import { TEACHER_LINKS } from "@/lib/nav";
import type { Classroom } from "@/lib/types";

export default function TeacherHome() {
  const { me } = useMe(["teacher", "school_admin", "admin"]);
  const { data, error, loading } = useApi<Classroom[]>(me ? "teacher/classes" : null);
  return (
    <>
      <Topbar links={TEACHER_LINKS} who={me?.first_name || me?.username} />
      <main className="container">
        <h1>Sinflarim</h1>
        <Alert>{error}</Alert>
        {loading && <Loading />}
        {data?.length === 0 && <p className="muted">Sizga hali sinf biriktirilmagan. Maktab administratoriga murojaat qiling.</p>}
        <div className="grid">
          {data?.map((c) => (
            <Link key={c.id} href={`/oqituvchi/sinf/${c.id}`} className="card" style={{ color: "inherit" }}>
              <h2 style={{ margin: 0 }}>
                {c.grade}-{c.letter}
              </h2>
              <div className="muted small">
                {c.school_name} · {c.group}-guruh · {c.student_count} o&apos;quvchi
              </div>
              <div className="small">
                Sinf kodi: <strong>{c.join_code}</strong>
              </div>
              {!c.uses_platform && <span className="badge">Nazorat sinfi</span>}
            </Link>
          ))}
        </div>
      </main>
    </>
  );
}
