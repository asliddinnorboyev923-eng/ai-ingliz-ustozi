import { AbsoluteFill } from "remotion";
import { theme } from "../theme";

/** Pastdagi o'zbekcha izoh — o'quvchi tushuntirishni o'qib ham boradi. */
export const Subtitle: React.FC<{ text: string }> = ({ text }) => {
  if (!text) return null;
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 48 }}>
      <div
        style={{
          background: "rgba(0,0,0,0.55)",
          color: theme.chalk,
          fontFamily: theme.font,
          fontSize: 34,
          padding: "14px 28px",
          borderRadius: 14,
          maxWidth: "80%",
          textAlign: "center",
          lineHeight: 1.35,
        }}
      >
        {text}
      </div>
    </AbsoluteFill>
  );
};
