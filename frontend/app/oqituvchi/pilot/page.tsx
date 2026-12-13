"use client";

import { Alert, Loading, Topbar } from "@/components/ui";
import { uzs } from "@/lib/format";
import { useApi, useMe } from "@/lib/hooks";
import { TEACHER_LINKS } from "@/lib/nav";

interface PilotRow {
  classroom_id: number;
  name: string;
  uses_platform: boolean;
  students: number;
  weekly_active_percent: number;
  pretest_avg: number | null;
  posttest_avg: number | null;
  growth: number | null;
  ai_teacher_mean_abs_diff: number | null;
  reviewed_attempts: number;
  ai_cost_per_student_uzs: number;
}

interface Pilot {
  classes: PilotRow[];
  groups: Record<"platform" | "control", { classes: number; avg_growth: number | null }>;
}

const n = (v: number | null) => (v === null ? "—" : v);

/** Sinov (pilot) natijalari: platformali va nazorat sinflari solishtiriladi. */
export default function PilotPage() {
  const { me } = useMe(["teacher", "school_admin", "admin"]);
  const { data, error, loading } = useApi<Pilot>(me ? "teacher/pilot-metrics" : null);
  return (
    <>
      <Topbar links={TEACHER_LINKS} who={me?.first_name || me?.username} />
      <main className="container">
        <h1>Sinov natijalari</h1>
        <p className="muted">
          Kirish va yakuniy test o&apos;rtasidagi o&apos;sish, haftalik faollik, AI va o&apos;qituvchi bahosi farqi,
          bir o&apos;quvchiga AI xarajati.
        </p>
        <Alert>{error}</Alert>
        {loading && <Loading />}
        {data && (
          <>
            <div className="grid">
              <div className="card">
                <h3>Platformali sinflar</h3>
                <p className="big">{n(data.groups.platform?.avg_growth ?? null)}</p>
                <p className="small muted">o&apos;rtacha o&apos;sish (10 ballik)</p>
              </div>
              <div className="card">
                <h3>Nazorat sinflari</h3>
                <p className="big">{n(data.groups.control?.avg_growth ?? null)}</p>
                <p className="small muted">o&apos;rtacha o&apos;sish (10 ballik)</p>
              </div>
            </div>
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th>Sinf</th>
                    <th>Turi</th>
                    <th>O&apos;quvchi</th>
                    <th>Haftalik faol</th>
                    <th>Kirish test</th>
                    <th>Yakuniy test</th>
                    <th>O&apos;sish</th>
                    <th>AI–o&apos;qituvchi farqi</th>
                    <th>AI xarajati / o&apos;quvchi</th>
                  </tr>
                </thead>
                <tbody>
                  {data.classes.map((r) => (
                    <tr key={r.classroom_id}>
                      <td>{r.name}</td>
                      <td>{r.uses_platform ? "Platforma" : "Nazorat"}</td>
                      <td>{r.students}</td>
                      <td>{r.weekly_active_percent}%</td>
                      <td>{n(r.pretest_avg)}</td>
                      <td>{n(r.posttest_avg)}</td>
                      <td>{n(r.growth)}</td>
                      <td>
                        {n(r.ai_teacher_mean_abs_diff)}{" "}
                        <span className="small muted">({r.reviewed_attempts} ta tekshirilgan)</span>
                      </td>
                      <td>{uzs(r.ai_cost_per_student_uzs)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </main>
    </>
  );
}
