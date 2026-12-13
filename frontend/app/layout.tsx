import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Ingliz tili ustozi",
  description: "4–11-sinf o'quvchilari uchun AI ingliz tili ustozi",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="uz">
      <body>{children}</body>
    </html>
  );
}
