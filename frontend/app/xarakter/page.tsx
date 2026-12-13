"use client";

import { PersonaPicker } from "@/components/student";
import { Alert, Topbar } from "@/components/ui";
import { useMe } from "@/lib/hooks";
import { STUDENT_LINKS } from "@/lib/nav";

export default function PersonaPage() {
  const { me, setMe, error } = useMe(["student"]);
  const s = me?.student;
  return (
    <>
      <Topbar links={STUDENT_LINKS} who={s?.display_name} />
      <main className="container">
        <h1>Ustozingni tanla</h1>
        <p className="muted">Hamma ustoz bir xil baho qo&apos;yadi — faqat gapirish uslubi boshqacha.</p>
        <Alert>{error}</Alert>
        {s && (
          <PersonaPicker
            value={s.persona}
            onChange={(persona) => setMe((m) => (m && m.student ? { ...m, student: { ...m.student, persona } } : m))}
          />
        )}
      </main>
    </>
  );
}
