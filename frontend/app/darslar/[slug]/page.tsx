"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import QuizForm from "@/components/QuizForm";
import SpeakingPractice from "@/components/SpeakingPractice";
import { ConsentNotice, LimitsBar } from "@/components/student";
import TutorModal from "@/components/TutorModal";
import { Alert, Loading, Topbar } from "@/components/ui";
import VideoPlayer from "@/components/VideoPlayer";
import WritingPractice from "@/components/WritingPractice";
import { api } from "@/lib/api";
import { useApi, useMe } from "@/lib/hooks";
import { STUDENT_LINKS } from "@/lib/nav";
import type { LessonDetail, Limits } from "@/lib/types";

type Tab = "video" | "quiz" | "speaking" | "writing";

export default function LessonPage() {
  const { slug } = useParams<{ slug: string }>();
  const { me, setMe } = useMe(["student"]);
  const { data: lesson, error, loading } = useApi<LessonDetail>(me ? `lessons/${slug}` : null);
  const [tab, setTab] = useState<Tab>("video");
  const [second, setSecond] = useState(0);
  const [asking, setAsking] = useState(false);
  const [pauseSignal, setPauseSignal] = useState<number>();
  const maxSent = useRef(0);
  const consent = me?.student?.has_ai_consent ?? false;

  const setLimits = useCallback((limits: Limits) => setMe((m) => (m ? { ...m, limits } : m)), [setMe]);

  // Ko'rilgan foizni har 10% da serverga yuboramiz
  useEffect(() => {
    if (!lesson?.duration_seconds) return;
    const percent = Math.min(100, Math.round((second / lesson.duration_seconds) * 100));
    if (percent >= maxSent.current + 10 || (percent >= 90 && maxSent.current < 90)) {
      maxSent.current = percent;
      api(`lessons/${slug}/progress`, { body: { watched_percent: percent } }).catch(() => undefined);
    }
  }, [second, lesson?.duration_seconds, slug]);

  return (
    <>
      <Topbar links={STUDENT_LINKS} who={me?.student?.display_name} />
      <main className="container">
        <p>
          <Link href="/darslar">← Darslar</Link>
        </p>
        <Alert>{error}</Alert>
        {loading && <Loading />}
        {lesson && (
          <>
            <div className="spread">
              <div>
                <h1 style={{ marginBottom: 0 }}>{lesson.title}</h1>
                <span className="muted">{lesson.title_en}</span>
              </div>
              <LimitsBar limits={me?.limits} />
            </div>
            <div className="tabs" role="tablist">
              {(
                [
                  ["video", "Video dars"],
                  ["quiz", "Mini test"],
                  ["speaking", "Gapirish"],
                  ["writing", "Yozish"],
                ] as [Tab, string][]
              ).map(([key, label]) => (
                <button
                  key={key}
                  role="tab"
                  aria-selected={tab === key}
                  className={tab === key ? "active" : ""}
                  onClick={() => setTab(key)}
                >
                  {label}
                </button>
              ))}
            </div>

            {tab === "video" && (
              <>
                <VideoPlayer
                  videoUrl={lesson.video_url}
                  duration={lesson.duration_seconds}
                  segments={lesson.segments}
                  onTime={setSecond}
                  pauseSignal={pauseSignal}
                />
                <div className="row" style={{ margin: "0.8rem 0" }}>
                  <button
                    onClick={() => {
                      setPauseSignal(Date.now());
                      setAsking(true);
                    }}
                    disabled={!consent}
                  >
                    ✋ Ustozdan so&apos;rash
                  </button>
                  {!consent && <span className="small muted">Ota-ona roziligidan keyin ochiladi</span>}
                </div>
                {lesson.vocabulary.length > 0 && (
                  <div className="card">
                    <h3>Yangi so&apos;zlar</h3>
                    <div className="row">
                      {lesson.vocabulary.map((v) => (
                        <span key={v.en} className="badge">
                          <strong>{v.en}</strong> — {v.uz}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}

            {tab === "quiz" &&
              (lesson.quizzes.length ? (
                lesson.quizzes.map((q) => <QuizForm key={q.slug} quiz={q} />)
              ) : (
                <p className="muted">Bu darsda test yo&apos;q.</p>
              ))}

            {tab === "speaking" &&
              (!consent ? (
                <ConsentNotice />
              ) : (
                lesson.speaking_tasks.map((t) => <SpeakingPractice key={t.id} task={t} onLimits={setLimits} />)
              ))}

            {tab === "writing" &&
              (!consent ? (
                <ConsentNotice />
              ) : (
                lesson.writing_tasks.map((t) => <WritingPractice key={t.id} task={t} onLimits={setLimits} />)
              ))}

            {asking && (
              <TutorModal slug={slug} second={second} onClose={() => setAsking(false)} onLimits={setLimits} />
            )}
          </>
        )}
      </main>
    </>
  );
}
