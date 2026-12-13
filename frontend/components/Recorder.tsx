"use client";

import { useEffect, useRef, useState } from "react";

export interface Recording {
  blob: Blob;
  filename: string;
  duration: number;
}

function pickMime(): string {
  if (typeof MediaRecorder === "undefined") return "";
  for (const t of ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"]) {
    if (MediaRecorder.isTypeSupported(t)) return t;
  }
  return "";
}

/** Mikrofon tugmasi: maxSeconds o'tganda o'zi to'xtaydi va onDone(yozuv) chaqiriladi. */
export default function Recorder({
  maxSeconds,
  disabled,
  onDone,
  onError,
}: {
  maxSeconds: number;
  disabled?: boolean;
  onDone: (r: Recording) => void;
  onError: (msg: string) => void;
}) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const recorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const started = useRef(0);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(
    () => () => {
      if (timer.current) clearInterval(timer.current);
      recorder.current?.stream.getTracks().forEach((t) => t.stop());
    },
    [],
  );

  async function start() {
    onError("");
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      onError("Bu brauzer ovoz yozishni qo'llab-quvvatlamaydi. Chrome yoki Safari'ning yangi versiyasini oching.");
      return;
    }
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      onError("Mikrofonga ruxsat berilmadi. Brauzer sozlamalaridan ruxsat bering.");
      return;
    }
    const mime = pickMime();
    const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
    chunks.current = [];
    rec.ondataavailable = (e) => {
      if (e.data.size) chunks.current.push(e.data);
    };
    rec.onstop = () => {
      const duration = Math.min(maxSeconds, (Date.now() - started.current) / 1000);
      if (duration < 1) {
        onError("Juda qisqa. Gapirib bo'lgach to'xtating.");
        return;
      }
      const type = (rec.mimeType || mime || "audio/webm").split(";")[0];
      const ext = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
      onDone({ blob: new Blob(chunks.current, { type }), filename: `recording.${ext}`, duration });
    };
    recorder.current = rec;
    started.current = Date.now();
    rec.start();
    setRecording(true);
    setSeconds(0);
    timer.current = setInterval(() => {
      const s = (Date.now() - started.current) / 1000;
      setSeconds(Math.floor(s));
      if (s >= maxSeconds) stop();
    }, 250);
  }

  function stop() {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    const rec = recorder.current;
    if (rec && rec.state !== "inactive") rec.stop();
    rec?.stream.getTracks().forEach((t) => t.stop());
    setRecording(false);
  }

  return (
    <div className="row">
      {!recording ? (
        <button className="big-btn" onClick={start} disabled={disabled}>
          🎤 Yozishni boshlash
        </button>
      ) : (
        <button className="big-btn danger" onClick={stop}>
          ■ To&apos;xtatish
        </button>
      )}
      {recording && (
        <span>
          <span className="rec-dot" /> {seconds} / {maxSeconds} soniya
        </span>
      )}
    </div>
  );
}
