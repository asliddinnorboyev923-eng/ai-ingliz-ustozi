"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { minutesLeft, PERSONAS } from "@/lib/format";
import type { Limits, Persona } from "@/lib/types";
import { Alert } from "./ui";

export function LimitsBar({ limits }: { limits?: Limits | null }) {
  if (!limits) return null;
  return (
    <div className="row small muted" aria-label="Bugungi limitlar">
      <span>🎤 Gapirish: {minutesLeft(limits.speaking.left_seconds)} qoldi</span>
      <span>✍️ Yozma: {limits.writing.left} ta qoldi</span>
      <span>❓ Savol: {limits.questions.left} ta qoldi</span>
    </div>
  );
}

export function ConsentNotice() {
  return (
    <Alert kind="warn">
      AI mashqlar (gapirish, yozish, ustozga savol) ota-onangiz rozilik bergandan keyin ochiladi. Video va testlar
      hozir ham ishlaydi. O&apos;qituvchingizdan ota-ona uchun havolani so&apos;rang.
    </Alert>
  );
}

export function PersonaPicker({ value, onChange }: { value: Persona; onChange: (p: Persona) => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function pick(p: Persona) {
    if (p === value) return;
    setBusy(true);
    setError("");
    try {
      await api("me/persona", { body: { persona: p } });
      onChange(p);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div>
      <div className="persona-grid">
        {PERSONAS.map((p) => (
          <button
            key={p.key}
            className={p.key === value ? "active" : ""}
            disabled={busy}
            onClick={() => pick(p.key)}
            aria-pressed={p.key === value}
          >
            <strong>{p.name}</strong>
            <br />
            <span className="small muted">{p.about}</span>
          </button>
        ))}
      </div>
      <Alert>{error}</Alert>
    </div>
  );
}
