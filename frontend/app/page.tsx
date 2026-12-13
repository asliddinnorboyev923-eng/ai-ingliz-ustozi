"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { api, getToken } from "@/lib/api";
import type { Me } from "@/lib/types";

export default function Home() {
  const router = useRouter();

  useEffect(() => {
    if (!getToken()) return;
    api<Me>("auth/me")
      .then((me) => {
        if (me.role === "student") router.replace("/darslar");
        else if (me.role === "school_admin") router.replace("/maktab");
        else router.replace("/oqituvchi");
      })
      .catch(() => undefined);
  }, [router]);

  return (
    <main className="container narrow">
      <h1 style={{ marginTop: "2rem" }}>AI Ingliz tili ustozi</h1>
      <p className="muted">Video dars, mashq va AI ustoz — 4–11-sinflar uchun.</p>
      <div className="card">
        <h2>Men o&apos;quvchiman</h2>
        <p className="muted">Sinf kodi, ismingiz va PIN kodingiz kerak.</p>
        <Link href="/kirish" className="btn big-btn">
          O&apos;quvchi sifatida kirish
        </Link>
      </div>
      <div className="card">
        <h2>Men o&apos;qituvchiman</h2>
        <Link href="/oqituvchi/kirish" className="btn secondary">
          O&apos;qituvchi kirishi
        </Link>
      </div>
      <p className="small muted">
        Ota-onalar: <Link href="/tolov">obuna va to&apos;lov</Link>
      </p>
    </main>
  );
}
