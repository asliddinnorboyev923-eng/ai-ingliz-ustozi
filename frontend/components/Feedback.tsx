"use client";

import { highlightPieces, personaName } from "@/lib/format";
import type { AIError, Persona } from "@/lib/types";
import { Score } from "./ui";

const CRITERIA: Record<string, string> = {
  accuracy: "Aniqlik",
  completeness: "To'liqlik",
  fluency: "Ravonlik",
  pronunciation: "Talaffuz",
  grammar: "Grammatika",
  mechanics: "Imlo va tinish belgilar",
  task: "Topshiriq",
  vocabulary: "Lug'at",
  coherence: "Izchillik",
};

export function ScoreList({ scores, overall }: { scores: Record<string, number>; overall: number | null }) {
  return (
    <div className="row">
      <Score value={overall} label="Umumiy" />
      {Object.entries(scores).map(([k, v]) => (
        <Score key={k} value={v} label={CRITERIA[k] ?? k} />
      ))}
    </div>
  );
}

export function PersonaBubble({ persona, text, audioUrl }: { persona: Persona; text: string; audioUrl?: string | null }) {
  if (!text) return null;
  return (
    <div className="alert info">
      <strong>{personaName(persona)} ustoz:</strong> {text}
      {audioUrl && (
        <div style={{ marginTop: 8 }}>
          <audio src={audioUrl} controls preload="none" />
        </div>
      )}
    </div>
  );
}

export function ErrorList({ errors }: { errors: AIError[] }) {
  if (!errors.length) return null;
  return (
    <ul>
      {errors.map((e, i) => (
        <li key={i}>
          <s className="muted">{e.original}</s> → <strong>{e.correction}</strong>
          {e.explanation_uz && <div className="small muted">{e.explanation_uz}</div>}
        </li>
      ))}
    </ul>
  );
}

export function HighlightedText({ text, errors }: { text: string; errors: AIError[] }) {
  return (
    <p style={{ whiteSpace: "pre-wrap" }}>
      {highlightPieces(text, errors).map((p, i) =>
        p.error ? (
          <mark key={i} className="err-mark" title={`${p.error.correction} — ${p.error.explanation_uz}`}>
            {p.text}
          </mark>
        ) : (
          <span key={i}>{p.text}</span>
        ),
      )}
    </p>
  );
}
