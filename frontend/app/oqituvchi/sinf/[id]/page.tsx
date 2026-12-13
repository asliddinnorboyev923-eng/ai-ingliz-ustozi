"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Alert, Loading, Score, Topbar } from "@/components/ui";
import { api } from "@/lib/api";
import { personaName, relativeDay } from "@/lib/format";
import { useApi, useMe } from "@/lib/hooks";
import { TEACHER_LINKS } from "@/lib/nav";
import type { Classroom, StudentRow, WeakTopic } from "@/lib/types";

interface Overview {
  classroom: Classroom;
  students: StudentRow[];
  weak_topics: WeakTopic[];
  inactive: StudentRow[];
  flagged_questions: number;
}

export default function ClassOverview() {
  const { id } = useParams<{ id: string }>();
  const { me } = useMe(["teacher", "school_admin", "admin"]);
  const { data, error, loading, reload } = useApi<Overview>(me ? `teacher/classes/${id}` : null);
  const [name, setName] = useState("");
  const [pin, setPin] = useState("");
  const [msg, setMsg] = useState("");
  const [addError, setAddError] = useState("");

  async function addStudent(e: React.FormEvent) {
    e.preventDefault();
    setAddError("");
    setMsg("");
    try {
      await api(`teacher/classes/${id}/students`, { body: { display_name: name, pin } });
      setMsg(`${name} qo'shildi. PIN: ${pin}`);
      setName("");
      setPin("");
      reload();
    } catch (err) {
      setAddError(err instanceof Error ? err.message : "Xatolik");
    }
  }

  const c = data?.classroom;
  return (
    <>
      <Topbar links={TEACHER_LINKS} who={me?.first_name || me?.username} />
      <main className="container">
        <p>
          <Link href="/oqituvchi">← Sinflarim</Link>
        </p>
        <Alert>{error}</Alert>
        {loading && !data && <Loading />}
        {c && data && (
          <>
            <div className="spread">
              <h1 style={{ margin: 0 }}>
                {c.grade}-{c.letter} sinf
              </h1>
              <div className="row">
                <Link className="btn" href={`/oqituvchi/sinf/${id}/rejim`}>
                  Sinf rejimi (proyektor)
                </Link>
                <Link className="btn secondary" href={`/oqituvchi/sinf/${id}/kartochkalar`}>
                  Kirish kartochkalari
                </Link>
              </div>
            </div>
            <p className="muted">
              Sinf kodi: <strong>{c.join_code}</strong> · {c.student_count} o&apos;quvchi
            </p>

            <div className="grid">
              <div className="card">
                <h3>Eng ko&apos;p xato qilingan mavzular</h3>
                {data.weak_topics.length === 0 && <p className="muted small">Hali ma&apos;lumot yo&apos;q</p>}
                <ol>
                  {data.weak_topics.map((t) => (
                    <li key={t.topic}>
                      {t.name_uz} — {t.errors} ta xato, {t.students} o&apos;quvchida
                    </li>
                  ))}
                </ol>
              </div>
              <div className="card">
                <h3>3 kundan beri faol emas</h3>
                {data.inactive.length === 0 && <p className="muted small">Hamma faol 👍</p>}
                <ul>
                  {data.inactive.map((s) => (
                    <li key={s.id}>
                      <Link href={`/oqituvchi/oquvchi/${s.id}`}>{s.display_name}</Link>{" "}
                      <span className="small muted">({relativeDay(s.last_activity)})</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="card">
                <h3>Mavzudan tashqari savollar</h3>
                <p className="big">{data.flagged_questions}</p>
                <p className="small muted">Nomaqbul deb belgilangan savollar soni</p>
              </div>
            </div>

            <h2>O&apos;quvchilar</h2>
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th>Ism</th>
                    <th>Darslar</th>
                    <th>Gapirish</th>
                    <th>Yozish</th>
                    <th>Test</th>
                    <th>Oxirgi faollik</th>
                    <th>Rozilik</th>
                  </tr>
                </thead>
                <tbody>
                  {data.students.map((s) => (
                    <tr key={s.id}>
                      <td>
                        <Link href={`/oqituvchi/oquvchi/${s.id}`}>{s.display_name}</Link>
                        <div className="small muted">{personaName(s.persona)}</div>
                      </td>
                      <td>{s.lessons_completed}</td>
                      <td>
                        <Score value={s.speaking_avg} />
                      </td>
                      <td>
                        <Score value={s.writing_avg} />
                      </td>
                      <td>
                        <Score value={s.quiz_avg} />
                      </td>
                      <td className={s.inactive ? "small" : "small muted"} style={s.inactive ? { color: "var(--low)" } : {}}>
                        {relativeDay(s.last_activity)}
                      </td>
                      <td>{s.has_ai_consent ? <span className="badge good">bor</span> : <span className="badge low">yo&apos;q</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <form onSubmit={addStudent} className="card" style={{ marginTop: "1rem" }}>
              <h3>O&apos;quvchi qo&apos;shish</h3>
              <div className="row">
                <input
                  aria-label="Ism familiya"
                  placeholder="Ism familiya"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  style={{ maxWidth: 280 }}
                />
                <input
                  aria-label="PIN"
                  placeholder="PIN (4 raqam)"
                  inputMode="numeric"
                  value={pin}
                  onChange={(e) => setPin(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  style={{ maxWidth: 160 }}
                />
                <button disabled={name.trim().length < 2 || pin.length < 4}>Qo&apos;shish</button>
              </div>
              <Alert>{addError}</Alert>
              <Alert kind="success">{msg}</Alert>
            </form>
          </>
        )}
      </main>
    </>
  );
}
