"use client";

import { useParams } from "next/navigation";
import StudentLogin from "@/components/StudentLogin";

// QR kod shu sahifaga olib keladi: sinf kodi tayyor, o'quvchi faqat ismini tanlab PIN kiritadi.
export default function ClassJoinPage() {
  const { code } = useParams<{ code: string }>();
  return (
    <main className="container">
      <h1>Darsga kirish</h1>
      <StudentLogin key={code} initialCode={code} />
    </main>
  );
}
