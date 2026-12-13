"use client";

import { useEffect, useRef, useState } from "react";
import { formatSeconds, segmentAt } from "@/lib/format";
import type { Segment } from "@/lib/types";

interface Props {
  videoUrl: string;
  duration: number;
  segments: Segment[];
  onTime: (second: number) => void;
  onPauseChange?: (paused: boolean) => void;
  pauseSignal?: number; // o'zgarsa — video to'xtaydi (masalan, "Ustozdan so'rash" ochilganda)
}

/**
 * Dars videosi. Video hali render qilinmagan bo'lsa (video_url bo'sh), dars ssenariysidagi
 * sahnalar slayd sifatida ko'rsatiladi — progress va "Ustozdan so'rash" baribir ishlaydi.
 */
export default function VideoPlayer({ videoUrl, duration, segments, onTime, onPauseChange, pauseSignal }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [second, setSecond] = useState(0);
  const [playing, setPlaying] = useState(false);
  const total = duration || segments[segments.length - 1]?.end_seconds || 0;

  useEffect(() => {
    if (pauseSignal === undefined) return;
    videoRef.current?.pause();
    setPlaying(false);
  }, [pauseSignal]);

  useEffect(() => {
    onPauseChange?.(!playing);
  }, [playing, onPauseChange]);

  // Slayd rejimi uchun taymer
  useEffect(() => {
    if (videoUrl || !playing) return;
    const t = setInterval(() => {
      setSecond((s) => {
        const next = Math.min(total, s + 1);
        if (next >= total) setPlaying(false);
        return next;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [videoUrl, playing, total]);

  useEffect(() => {
    onTime(second);
  }, [second, onTime]);

  if (videoUrl) {
    return (
      <div className="player">
        <video
          ref={videoRef}
          src={videoUrl}
          controls
          playsInline
          onTimeUpdate={(e) => setSecond(Math.floor(e.currentTarget.currentTime))}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
        />
      </div>
    );
  }

  const seg = segmentAt(segments, second);
  return (
    <div className="player" aria-live="polite">
      <div className="small" style={{ opacity: 0.7 }}>
        Video tayyorlanmoqda — hozircha dars slaydlari ({formatSeconds(second)} / {formatSeconds(total)})
      </div>
      {seg && (
        <>
          <div className="en">{seg.text_en}</div>
          <div className="uz">{seg.text_uz}</div>
        </>
      )}
      <div className="row">
        <button onClick={() => setPlaying((p) => !p)}>{playing ? "⏸ To'xtatish" : "▶ Boshlash"}</button>
        <input
          type="range"
          min={0}
          max={total}
          value={second}
          onChange={(e) => setSecond(Number(e.target.value))}
          aria-label="Vaqt"
          style={{ flex: 1 }}
        />
      </div>
    </div>
  );
}
