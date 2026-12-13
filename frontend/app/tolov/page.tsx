"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Alert, Loading } from "@/components/ui";
import { api } from "@/lib/api";
import { uzs } from "@/lib/format";

interface Plan {
  code: string;
  name: string;
  monthly_price_uzs: number;
  max_students: number;
}

interface Quote {
  months: number;
  bonus_months: number;
  amount_uzs: number;
  total_months?: number;
}

/** Ota-ona obunasi: paket va muddatni tanlash, farzand havola kodi bilan to'lov. */
export default function BillingPage() {
  const router = useRouter();
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const [plan, setPlan] = useState("individual");
  const [months, setMonths] = useState(9);
  const [quote, setQuote] = useState<Quote | null>(null);
  const [codes, setCodes] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Plan[]>("billing/plans", { auth: false })
      .then(setPlans)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    api<Quote>(`billing/quote?plan=${plan}&months=${months}`, { auth: false })
      .then(setQuote)
      .catch(() => setQuote(null));
  }, [plan, months]);

  async function pay(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const list = codes
        .split(/[\s,]+/)
        .map((c) => c.trim())
        .filter(Boolean);
      const res = await api<{ payment_id: string; checkout_url: string }>("billing/checkout", {
        auth: false,
        body: { plan, months, codes: list },
      });
      router.push(`/tolov/${res.payment_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="container" style={{ maxWidth: 760 }}>
      <p>
        <Link href="/">← Bosh sahifa</Link>
      </p>
      <h1>Obuna</h1>
      <p className="muted">9 oy oldindan to&apos;lasangiz — 1 oy bepul.</p>
      <Alert>{error}</Alert>
      {!plans && !error && <Loading />}
      {plans && (
        <form onSubmit={pay}>
          <div className="grid">
            {plans.map((p) => (
              <label key={p.code} className={`card ${plan === p.code ? "" : ""}`} style={{ cursor: "pointer", borderColor: plan === p.code ? "var(--primary)" : undefined }}>
                <span className="field-inline">
                  <input type="radio" name="plan" checked={plan === p.code} onChange={() => setPlan(p.code)} />
                  <strong>{p.name}</strong>
                </span>
                <div className="big">{uzs(p.monthly_price_uzs)}</div>
                <div className="small muted">oyiga · {p.max_students} ta farzandgacha</div>
              </label>
            ))}
          </div>
          <div className="card">
            <label htmlFor="months">Muddat (oy)</label>
            <select id="months" value={months} onChange={(e) => setMonths(Number(e.target.value))} style={{ maxWidth: 200 }}>
              {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                <option key={m} value={m}>
                  {m} oy
                </option>
              ))}
            </select>
            {quote && (
              <p>
                Jami: <strong>{uzs(quote.amount_uzs)}</strong>
                {quote.bonus_months > 0 && <span className="badge good"> +{quote.bonus_months} oy bepul</span>}
              </p>
            )}
            <label htmlFor="codes">Farzand havola kodi (maktabdan olingan; bir nechta bo&apos;lsa — vergul bilan)</label>
            <input id="codes" value={codes} onChange={(e) => setCodes(e.target.value)} />
            <p>
              <button disabled={busy || !codes.trim()}>To&apos;lovga o&apos;tish</button>
            </p>
          </div>
        </form>
      )}
    </main>
  );
}
