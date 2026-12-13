"use client";

import Link from "next/link";
import StudentLogin from "@/components/StudentLogin";

export default function StudentLoginPage() {
  return (
    <main className="container narrow">
      <p>
        <Link href="/">← Bosh sahifa</Link>
      </p>
      <h1>O&apos;quvchi kirishi</h1>
      <StudentLogin />
    </main>
  );
}
