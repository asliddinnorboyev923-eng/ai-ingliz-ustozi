"use client";

import Link from "next/link";
import { useState } from "react";
import { Alert, Loading, Topbar } from "@/components/ui";
import { api } from "@/lib/api";
import { uzs } from "@/lib/format";
import { useApi, useMe } from "@/lib/hooks";
import type { Classroom } from "@/lib/types";

interface SchoolOverview {
  school: string | null;
  classrooms: (Classroom & { teacher: string | null; teacher_id: number | null; consent_percent: number; ai_cost_30d_uzs: number })[];
  teachers: { id: number; name: string; phone: string }[];
}

export default function SchoolAdmin() {
  const { me } = useMe(["school_admin", "admin"]);
  const { data, error, loading, reload } = useApi<SchoolOverview>(me ? "school/overview" : null);
  const [grade, setGrade] = useState("5");
  const [letter, setLetter] = useState("A");
  const [teacher, setTeacher] = useState("");
  const [formError, setFormError] = useState("");

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    try {
      await api("school/classrooms", {
        body: { grade: Number(grade), letter, teacher_id: teacher ? Number(teacher) : null },
      });
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Xatolik");
    }
  }

  async function update(id: number, body: Record<string, unknown>) {
    try {
      await api(`school/classrooms/${id}`, { method: "PATCH", body });
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Xatolik");
    }
  }

  const total = data?.classrooms.reduce((s, c) => s + c.ai_cost_30d_uzs, 0) ?? 0;

  return (
    <>
      <Topbar links={[{ href: "/maktab", label: "Maktab" }, { href: "/oqituvchi", label: "Sinflar" }]} who={me?.username} />
      <main className="container">
        <h1>{data?.school ?? "Maktab"}</h1>
        <Alert>{error || formError}</Alert>
        {loading && !data && <Loading />}
        {data && (
          <>
            <p className="muted">Oxirgi 30 kunda AI xarajati: {uzs(total)}</p>
            <table>
              <thead>
                <tr>
                  <th>Sinf</th>
                  <th>O&apos;qituvchi</th>
                  <th>O&apos;quvchi</th>
                  <th>Rozilik</th>
                  <th>AI xarajati (30 kun)</th>
                  <th>Platforma</th>
                </tr>
              </thead>
              <tbody>
                {data.classrooms.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <Link href={`/oqituvchi/sinf/${c.id}`}>
                        {c.grade}-{c.letter}
                      </Link>{" "}
                      <span className="small muted">{c.join_code}</span>
                    </td>
                    <td>
                      <select
                        aria-label="O'qituvchi"
                        value={c.teacher_id ?? ""}
                        onChange={(e) => update(c.id, { teacher_id: e.target.value ? Number(e.target.value) : null })}
                      >
                        <option value="">—</option>
                        {data.teachers.map((t) => (
                          <option key={t.id} value={t.id}>
                            {t.name}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>{c.student_count}</td>
                    <td>{c.consent_percent}%</td>
                    <td>{uzs(c.ai_cost_30d_uzs)}</td>
                    <td>
                      <label className="field-inline">
                        <input
                          type="checkbox"
                          checked={c.uses_platform}
                          onChange={(e) => update(c.id, { uses_platform: e.target.checked })}
                        />
                        {c.uses_platform ? "ha" : "nazorat"}
                      </label>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <form onSubmit={create} className="card" style={{ marginTop: "1rem" }}>
              <h3>Yangi sinf</h3>
              <div className="row">
                <select aria-label="Sinf" value={grade} onChange={(e) => setGrade(e.target.value)} style={{ maxWidth: 110 }}>
                  {[4, 5, 6, 7, 8, 9, 10, 11].map((g) => (
                    <option key={g} value={g}>
                      {g}-sinf
                    </option>
                  ))}
                </select>
                <input
                  aria-label="Harf"
                  value={letter}
                  onChange={(e) => setLetter(e.target.value.toUpperCase().slice(0, 2))}
                  style={{ maxWidth: 80 }}
                />
                <select aria-label="O'qituvchi" value={teacher} onChange={(e) => setTeacher(e.target.value)} style={{ maxWidth: 240 }}>
                  <option value="">O&apos;qituvchi (keyin)</option>
                  {data.teachers.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name}
                    </option>
                  ))}
                </select>
                <button>Yaratish</button>
              </div>
            </form>
          </>
        )}
      </main>
    </>
  );
}
