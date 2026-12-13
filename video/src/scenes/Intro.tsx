import { AbsoluteFill, interpolate, OffthreadVideo, useCurrentFrame } from "remotion";
import { theme } from "../theme";
import type { Scene } from "../types";
import { Subtitle } from "./Subtitle";

/** Kirish: HeyGen avatar videosi uchun joy. Video bo'lmasa — dars nomi va avatar belgisi. */
export const Intro: React.FC<{ scene: Scene; title: string; titleEn: string; heygenVideo?: string }> = ({
  scene,
  title,
  titleEn,
  heygenVideo,
}) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 15], [0, 1], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: theme.bg, fontFamily: theme.font, color: theme.chalk }}>
      {heygenVideo && scene.heygen ? (
        <OffthreadVideo src={heygenVideo} />
      ) : (
        <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", gap: 24, opacity }}>
          <div
            style={{
              width: 220,
              height: 220,
              borderRadius: "50%",
              background: theme.blue,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 110,
            }}
          >
            👩‍🏫
          </div>
          <div style={{ fontSize: 84, fontWeight: 800 }}>{titleEn}</div>
          <div style={{ fontSize: 44, color: theme.muted }}>{title}</div>
        </AbsoluteFill>
      )}
      <Subtitle text={scene.text_uz} />
    </AbsoluteFill>
  );
};
