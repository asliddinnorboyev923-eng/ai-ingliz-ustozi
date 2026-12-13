"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { logout } from "@/lib/api";
import { scoreColor } from "@/lib/format";

export function Alert({ kind = "error", children }: { kind?: "error" | "info" | "success" | "warn"; children: React.ReactNode }) {
  if (!children) return null;
  return (
    <div className={`alert ${kind}`} role={kind === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}

export function Loading({ text = "Yuklanmoqda..." }: { text?: string }) {
  return <p className="muted">{text}</p>;
}

export function Score({ value, label }: { value: number | null | undefined; label?: string }) {
  const color = scoreColor(value);
  return (
    <span className={`badge ${color === "none" ? "" : color}`}>
      {label ? `${label}: ` : ""}
      {value === null || value === undefined ? "—" : `${value}/10`}
    </span>
  );
}

export function Topbar({ links = [], who }: { links?: { href: string; label: string }[]; who?: string }) {
  const router = useRouter();
  return (
    <header className="topbar no-print">
      <Link href="/" className="brand">
        AI Ingliz tili ustozi
      </Link>
      <nav>
        {links.map((l) => (
          <Link key={l.href} href={l.href}>
            {l.label}
          </Link>
        ))}
        {who && <span className="muted small">{who}</span>}
        <button
          className="secondary"
          onClick={async () => {
            await logout();
            router.replace("/");
          }}
        >
          Chiqish
        </button>
      </nav>
    </header>
  );
}

export function ProgressBar({ percent }: { percent: number }) {
  return (
    <div className="progress" aria-label={`${Math.round(percent)}%`}>
      <span style={{ width: `${Math.min(100, Math.max(0, percent))}%` }} />
    </div>
  );
}
