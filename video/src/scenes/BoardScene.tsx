import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { theme } from "../theme";
import type { Scene } from "../types";
import { Subtitle } from "./Subtitle";

/** Doska: sarlavha va inglizcha qatorlar birin-ketin paydo bo'ladi. */
export const BoardScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const lines = scene.lines?.length ? scene.lines : [scene.text_en];
  // Qatorlar sahnaning birinchi 60% qismida taqsimlanadi
  const step = Math.max(10, Math.floor((durationInFrames * 0.6) / lines.length));
  return (
    <AbsoluteFill style={{ background: theme.bg, fontFamily: theme.font, padding: 70 }}>
      <div
        style={{
          background: theme.board,
          border: "14px solid #6b4f2a",
          borderRadius: 18,
          flex: 1,
          padding: "50px 70px",
          color: theme.chalk,
        }}
      >
        {scene.title && <div style={{ fontSize: 64, fontWeight: 800, color: theme.accent, marginBottom: 40 }}>{scene.title}</div>}
        {lines.map((line, i) => {
          const s = spring({ frame: frame - i * step, fps, config: { damping: 200 } });
          return (
            <div
              key={i}
              style={{
                fontSize: 70,
                fontWeight: 700,
                margin: "18px 0",
                opacity: s,
                transform: `translateX(${interpolate(s, [0, 1], [-40, 0])}px)`,
              }}
            >
              {line}
            </div>
          );
        })}
      </div>
      <Subtitle text={scene.text_uz} />
    </AbsoluteFill>
  );
};
