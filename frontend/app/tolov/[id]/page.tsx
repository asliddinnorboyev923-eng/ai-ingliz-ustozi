"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Alert, Loading } from "@/components/ui";
import { api } from "@/lib/api";
import { uzs } from "@/lib/format";

interface FakePayment {
  status: string;
  amount_uzs: number;
  plan: string;
  months: number;
  bonus_months: number;
}

/** DEMO to'lov sahifasi (PAYMENT_PROVIDER=fake). Haqiqiy to'lov tizimi tanlangach almashtiriladi. */
export default function FakePaymentPage() {
  const { id } = useParams<{ id: string }>();
  const [p, setP] = useState<FakePayment | null>(null);
  const [error, setError] = useState("");
  const [result, setResult] = useState("");

  useEffect(() => {
    api<FakePayment>(`billing/fake/${id}`, { auth: false })
      .then(setP)
      .catch(() => setError("To'lov topilmadi."));
  }, [id]);

  async function confirm() {
    try {
      const r = await api<{ subscription: { ends_on: string } }>(`billing/fake/${id}`, { auth: false, method: "POST" });
      setResult(`Obuna faollashdi. Tugash sanasi: ${r.subscription.ends_on}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    }
  }

  return (
    <main className="container narrow">
      <h1>To&apos;lov</h1>
      <Alert kind="warn">Bu sinov sahifasi — haqiqiy pul yechilmaydi.</Alert>
      <Alert>{error}</Alert>
      {!p && !error && <Loading />}
      {p && (
        <div className="card">
          <p>
            {p.plan} · {p.months} oy{p.bonus_months ? ` + ${p.bonus_months} oy bepul` : ""}
          </p>
          <p className="big">{uzs(p.amount_uzs)}</p>
          {result ? (
            <Alert kind="success">{result}</Alert>
          ) : p.status === "paid" ? (
            <Alert kind="success">To&apos;langan.</Alert>
          ) : (
            <button onClick={confirm}>To&apos;lashni tasdiqlash (demo)</button>
          )}
        </div>
      )}
    </main>
  );
}
