import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { theme } from "../theme";
import type { Scene } from "../types";
import { Subtitle } from "./Subtitle";

export const Outro: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame, fps });
  return (
    <AbsoluteFill
      style={{ background: theme.bg, fontFamily: theme.font, justifyContent: "center", alignItems: "center", gap: 30 }}
    >
      <div style={{ fontSize: 140, transform: `scale(${s})` }}>⭐</div>
      <div style={{ fontSize: 80, fontWeight: 800, color: theme.accent }}>{scene.text_en}</div>
      <Subtitle text={scene.text_uz} />
    </AbsoluteFill>
  );
};
