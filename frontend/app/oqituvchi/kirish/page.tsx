"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Alert } from "@/components/ui";
import { api, setToken } from "@/lib/api";
import type { Me } from "@/lib/types";

export default function TeacherLogin() {
  const router = useRouter();
  const [phone, setPhone] = useState("+998");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api<{ token: string; user: Me }>("auth/teacher/login", {
        body: { phone, password },
        auth: false,
      });
      setToken(res.token);
      router.push(res.user.role === "school_admin" ? "/maktab" : "/oqituvchi");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="container narrow">
      <p>
        <Link href="/">← Bosh sahifa</Link>
      </p>
      <h1>O&apos;qituvchi kirishi</h1>
      <form onSubmit={submit} className="card">
        <label htmlFor="phone">Telefon raqam</label>
        <input id="phone" value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="tel" />
        <label htmlFor="password">Parol</label>
        <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <Alert>{error}</Alert>
        <p>
          <button disabled={busy || !password}>Kirish</button>
        </p>
      </form>
    </main>
  );
}
