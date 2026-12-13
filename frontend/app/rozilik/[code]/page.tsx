"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Alert, Loading } from "@/components/ui";
import { api } from "@/lib/api";

interface ConsentPage {
  student_first_name: string;
  school: string;
  grade: number;
  document_version: string;
  text: string;
  current: { ai_allowed: boolean; signed_at: string; revoked: boolean } | null;
}

/** Ota-ona roziligi: matnni o'qib, AI mashqlarga ruxsat beradi yoki rad etadi. Istalgan vaqt o'zgartirsa bo'ladi. */
export default function ConsentPageView() {
  const { code } = useParams<{ code: string }>();
  const [page, setPage] = useState<ConsentPage | null>(null);
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [read, setRead] = useState(false);
  const [done, setDone] = useState<string>("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<ConsentPage>(`consent/${code}`, { auth: false })
      .then(setPage)
      .catch(() => setError("Havola noto'g'ri yoki eskirgan. O'qituvchidan yangisini so'rang."));
  }, [code]);

  async function submit(aiAllowed: boolean) {
    setBusy(true);
    setError("");
    try {
      await api(`consent/${code}`, {
        auth: false,
        body: { parent_full_name: name, parent_phone: phone, ai_allowed: aiAllowed, confirm_read: read },
      });
      setDone(
        aiAllowed
          ? "Rahmat! Farzandingiz uchun AI mashqlar ochildi."
          : "Qaroringiz saqlandi. AI mashqlar yopiq, video va testlar ishlayveradi.",
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="container" style={{ maxWidth: 760 }}>
      <h1>Ota-ona roziligi</h1>
      <Alert>{error}</Alert>
      {!page && !error && <Loading />}
      {page && (
        <>
          <p>
            <strong>{page.student_first_name}</strong> · {page.grade}-sinf · {page.school}
          </p>
          {page.current && !page.current.revoked && (
            <Alert kind="info">
              Hozirgi holat: AI mashqlar {page.current.ai_allowed ? "ruxsat etilgan" : "yopiq"} (
              {new Date(page.current.signed_at).toLocaleDateString("uz-UZ")}). Quyida o&apos;zgartirishingiz mumkin.
            </Alert>
          )}
          <div className="card" style={{ whiteSpace: "pre-wrap", maxHeight: 420, overflow: "auto" }}>
            {page.text}
          </div>
          <p className="small muted">Hujjat versiyasi: {page.document_version}</p>
          {done ? (
            <Alert kind="success">{done}</Alert>
          ) : (
            <div className="card">
              <label htmlFor="pname">Ota-onaning to&apos;liq ismi</label>
              <input id="pname" value={name} onChange={(e) => setName(e.target.value)} />
              <label htmlFor="pphone">Telefon (ixtiyoriy)</label>
              <input id="pphone" value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="tel" />
              <label className="field-inline" style={{ marginTop: "0.8rem" }}>
                <input type="checkbox" checked={read} onChange={(e) => setRead(e.target.checked)} />
                Matnni o&apos;qib chiqdim
              </label>
              <div className="row" style={{ marginTop: "1rem" }}>
                <button disabled={busy || !read || name.trim().length < 3} onClick={() => submit(true)}>
                  Roziman
                </button>
                <button className="secondary" disabled={busy || !read || name.trim().length < 3} onClick={() => submit(false)}>
                  Rozi emasman
                </button>
              </div>
            </div>
          )}
        </>
      )}
    </main>
  );
}
