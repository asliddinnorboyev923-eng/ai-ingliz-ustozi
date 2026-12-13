"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, setToken } from "@/lib/api";
import type { Me } from "@/lib/types";
import { Alert } from "./ui";

interface ClassInfo {
  classroom: { grade: number; letter: string; group: string; school: string };
  students: { id: number; display_name: string }[];
}

/** O'quvchi kirishi: sinf kodi → ismini tanlash → PIN. Planshetda ham qulay. */
export default function StudentLogin({ initialCode = "" }: { initialCode?: string }) {
  const router = useRouter();
  const [code, setCode] = useState(initialCode.toUpperCase());
  const [info, setInfo] = useState<ClassInfo | null>(null);
  const [student, setStudent] = useState<{ id: number; display_name: string } | null>(null);
  const [pin, setPin] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function findClass(e?: React.FormEvent) {
    e?.preventDefault();
    setError("");
    setBusy(true);
    try {
      setInfo(await api<ClassInfo>(`classrooms/${encodeURIComponent(code.trim())}/students`, { auth: false }));
    } catch {
      setError("Bunday sinf kodi topilmadi. O'qituvchingizdan so'rang.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    // QR orqali kelganda sinf kodi tayyor — ro'yxatni darhol ochamiz
    if (initialCode) findClass();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialCode]);

  async function login(e: React.FormEvent) {
    e.preventDefault();
    if (!student) return;
    setError("");
    setBusy(true);
    try {
      const res = await api<{ token: string; user: Me }>("auth/student/login", {
        body: { join_code: code.trim(), student_id: student.id, pin },
        auth: false,
      });
      setToken(res.token);
      router.push("/darslar");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Xatolik");
      setPin("");
    } finally {
      setBusy(false);
    }
  }

  if (!info) {
    return (
      <form onSubmit={findClass} className="card">
        <h2>Sinf kodini kiriting</h2>
        <input
          aria-label="Sinf kodi"
          value={code}
          onChange={(e) => setCode(e.target.value.toUpperCase())}
          placeholder="Masalan: DEMA5A"
          maxLength={8}
          autoFocus
        />
        <Alert>{error}</Alert>
        <p>
          <button disabled={busy || code.trim().length < 4} className="big-btn">
            Davom etish
          </button>
        </p>
      </form>
    );
  }

  if (!student) {
    return (
      <div className="card">
        <div className="spread">
          <h2>
            {info.classroom.grade}-{info.classroom.letter} sinf · ismingizni tanlang
          </h2>
          <button className="secondary" onClick={() => setInfo(null)}>
            Boshqa sinf
          </button>
        </div>
        <p className="muted small">{info.classroom.school}</p>
        <div className="names">
          {info.students.map((s) => (
            <button key={s.id} onClick={() => setStudent(s)}>
              {s.display_name}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <form onSubmit={login} className="card">
      <h2>Salom, {student.display_name}!</h2>
      <label htmlFor="pin">PIN kodingiz (4 ta raqam)</label>
      <input
        id="pin"
        className="pin"
        inputMode="numeric"
        type="password"
        value={pin}
        onChange={(e) => setPin(e.target.value.replace(/\D/g, "").slice(0, 6))}
        autoFocus
      />
      <Alert>{error}</Alert>
      <div className="row" style={{ marginTop: "1rem" }}>
        <button disabled={busy || pin.length < 4} className="big-btn">
          Kirish
        </button>
        <button type="button" className="secondary" onClick={() => setStudent(null)}>
          Bu men emas
        </button>
      </div>
    </form>
  );
}
