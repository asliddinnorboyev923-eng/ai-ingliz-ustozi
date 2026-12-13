"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Alert, Loading } from "@/components/ui";
import { useApi, useMe } from "@/lib/hooks";
import { fetchQrObjectUrl } from "@/lib/qr";
import type { DialogCard } from "@/lib/types";

interface ClassMode {
  join_url: string;
  join_code: string;
  students: { id: number; display_name: string }[];
  lesson: { slug: string; title: string; video_url: string; dialog_cards: DialogCard[] } | null;
  lessons: { slug: string; title: string; order: number }[];
  tablets_hint: string;
}

/** Proyektor rejimi: katta QR, dars videosi va dialog kartochkalari (6 planshetli sinf uchun). */
export default function ProjectorMode() {
  const { id } = useParams<{ id: string }>();
  const { me } = useMe(["teacher", "school_admin", "admin"]);
  const [lesson, setLesson] = useState("");
  const { data, error, loading } = useApi<ClassMode>(
    me ? `teacher/classes/${id}/class-mode${lesson ? `?lesson=${lesson}` : ""}` : null,
  );
  const [qr, setQr] = useState("");
  const [card, setCard] = useState(0);

  useEffect(() => {
    if (!me) return;
    let url = "";
    fetchQrObjectUrl(id)
      .then((u) => {
        url = u;
        setQr(u);
      })
      .catch(() => undefined);
    return () => {
      if (url) URL.revokeObjectURL(url);
    };
  }, [id, me]);

  useEffect(() => setCard(0), [lesson]);

  const cards = data?.lesson?.dialog_cards ?? [];

  return (
    <main className="container projector">
      <div className="spread no-print">
        <Link href={`/oqituvchi/sinf/${id}`}>← Sinf</Link>
        <select value={lesson} onChange={(e) => setLesson(e.target.value)} style={{ maxWidth: 360 }} aria-label="Dars">
          <option value="">— Darsni tanlang —</option>
          {data?.lessons.map((l) => (
            <option key={l.slug} value={l.slug}>
              {l.order}. {l.title}
            </option>
          ))}
        </select>
      </div>
      <Alert>{error}</Alert>
      {loading && !data && <Loading />}
      {data && (
        <div className="grid" style={{ gridTemplateColumns: "minmax(260px, 1fr) 2fr", alignItems: "start" }}>
          <div className="card" style={{ textAlign: "center" }}>
            {qr ? <img src={qr} alt="Sinfga kirish QR kodi" style={{ width: "100%", maxWidth: 320 }} /> : <Loading />}
            <div className="big">{data.join_code}</div>
            <p className="small muted">{data.tablets_hint}</p>
          </div>
          <div>
            {data.lesson?.video_url && (
              <div className="player" style={{ marginBottom: "1rem" }}>
                <video src={data.lesson.video_url} controls />
              </div>
            )}
            {cards.length > 0 ? (
              <div className="card">
                <div className="dialog-card">
                  <div>A: {cards[card]?.a}</div>
                  <div style={{ color: "var(--primary)" }}>B: {cards[card]?.b}</div>
                </div>
                <div className="row">
                  <button className="secondary" disabled={card === 0} onClick={() => setCard((c) => c - 1)}>
                    ← Oldingi
                  </button>
                  <span>
                    {card + 1} / {cards.length}
                  </span>
                  <button disabled={card >= cards.length - 1} onClick={() => setCard((c) => c + 1)}>
                    Keyingi →
                  </button>
                </div>
              </div>
            ) : (
              <p className="muted">Dialog kartochkalarini ko&apos;rish uchun darsni tanlang.</p>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
