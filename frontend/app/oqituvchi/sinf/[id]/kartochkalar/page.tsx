"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui";
import { api } from "@/lib/api";
import { useMe } from "@/lib/hooks";
import { fetchQrObjectUrl } from "@/lib/qr";

interface CardRow {
  student_id: number;
  display_name: string;
  pin: string;
}

/** Bosma kirish kartochkalari. Yaratilganda barcha PIN'lar yangilanadi (eskisi ishlamaydi). */
export default function LoginCards() {
  const { id } = useParams<{ id: string }>();
  const { me } = useMe(["teacher", "school_admin", "admin"]);
  const [cards, setCards] = useState<CardRow[] | null>(null);
  const [joinCode, setJoinCode] = useState("");
  const [qr, setQr] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!me) return;
    fetchQrObjectUrl(id).then(setQr).catch(() => undefined);
    api<{ classroom: { join_code: string } }>(`teacher/classes/${id}`)
      .then((d) => setJoinCode(d.classroom.join_code))
      .catch(() => undefined);
  }, [id, me]);

  async function generate() {
    if (!window.confirm("Barcha o'quvchilarga yangi PIN beriladi, eskilari ishlamay qoladi. Davom etasizmi?")) return;
    setBusy(true);
    setError("");
    try {
      const res = await api<{ cards: CardRow[] }>(`teacher/classes/${id}/login-cards`, { body: {} });
      setCards(res.cards);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="container">
      <div className="no-print">
        <p>
          <Link href={`/oqituvchi/sinf/${id}`}>← Sinf</Link>
        </p>
        <h1>Kirish kartochkalari</h1>
        <p className="muted">
          Har bir o&apos;quvchiga kartochka: sinf kodi, ismi va PIN. Chop eting va qirqib tarqating. PIN&apos;lar faqat
          shu sahifada bir marta ko&apos;rinadi.
        </p>
        <Alert>{error}</Alert>
        <div className="row">
          <button onClick={generate} disabled={busy}>
            Yangi PIN&apos;lar bilan yaratish
          </button>
          {cards && <button onClick={() => window.print()}>Chop etish</button>}
        </div>
      </div>
      {cards && (
        <div className="grid" style={{ marginTop: "1rem" }}>
          {cards.map((c) => (
            <div key={c.student_id} className="card print-card">
              <div className="spread">
                <div>
                  <div className="small muted">AI Ingliz tili ustozi</div>
                  <div className="big">{c.display_name}</div>
                  <div>
                    Sinf kodi: <strong>{joinCode}</strong>
                  </div>
                  <div>
                    PIN: <strong style={{ letterSpacing: "0.2em" }}>{c.pin}</strong>
                  </div>
                </div>
                {qr && <img src={qr} alt="" style={{ width: 90 }} />}
              </div>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
