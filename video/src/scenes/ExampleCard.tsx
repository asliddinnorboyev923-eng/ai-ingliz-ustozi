import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { theme } from "../theme";
import type { Scene } from "../types";
import { Subtitle } from "./Subtitle";

/** Misol: ikki kishilik dialog pufakchalari navbat bilan chiqadi. */
export const ExampleCard: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const dialog = scene.dialog?.length ? scene.dialog : [["", scene.text_en] as [string, string]];
  const speakers = Array.from(new Set(dialog.map(([who]) => who)));
  const step = Math.max(15, Math.floor((durationInFrames * 0.7) / dialog.length));
  return (
    <AbsoluteFill style={{ background: theme.bg, fontFamily: theme.font, padding: "70px 120px", gap: 26 }}>
      {scene.title && <div style={{ fontSize: 58, fontWeight: 800, color: theme.accent }}>{scene.title}</div>}
      {dialog.map(([who, text], i) => {
        const s = spring({ frame: frame - i * step, fps, config: { damping: 200 } });
        const right = speakers.indexOf(who) % 2 === 1;
        return (
          <div key={i} style={{ display: "flex", justifyContent: right ? "flex-end" : "flex-start", opacity: s }}>
            <div
              style={{
                background: right ? theme.blue : theme.chalk,
                color: right ? "#fff" : theme.bg,
                borderRadius: 28,
                padding: "22px 34px",
                maxWidth: "70%",
                fontSize: 52,
                transform: `scale(${0.9 + 0.1 * s})`,
              }}
            >
              {who && <div style={{ fontSize: 30, opacity: 0.7, fontWeight: 700 }}>{who}</div>}
              {text}
            </div>
          </div>
        );
      })}
      <Subtitle text={scene.text_uz} />
    </AbsoluteFill>
  );
};
