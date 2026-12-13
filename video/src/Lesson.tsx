import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { BoardScene } from "./scenes/BoardScene";
import { ExampleCard } from "./scenes/ExampleCard";
import { Intro } from "./scenes/Intro";
import { Outro } from "./scenes/Outro";
import { buildSegments, toFrames } from "./timing";
import type { LessonProps, Scene } from "./types";

function audioSrc(src: string): string {
  return /^https?:\/\//.test(src) ? src : staticFile(src);
}

/** Bitta dars videosi: YAML'dagi sahnalar ketma-ket, vaqtlari backend segmentlari bilan bir xil. */
export const Lesson: React.FC<LessonProps> = (props) => {
  const segments = buildSegments(props.scenes);
  return (
    <AbsoluteFill style={{ background: "#0f1830" }}>
      {props.scenes.map((scene, i) => {
        const seg = segments[i];
        return (
          <Sequence
            key={i}
            from={toFrames(seg.start_seconds, props.fps)}
            durationInFrames={toFrames(seg.end_seconds - seg.start_seconds, props.fps)}
            name={`${i + 1}. ${scene.kind}`}
          >
            <SceneView scene={scene} lesson={props} />
            {scene.audio && <Audio src={audioSrc(scene.audio)} />}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

const SceneView: React.FC<{ scene: Scene; lesson: LessonProps }> = ({ scene, lesson }) => {
  switch (scene.kind) {
    case "intro":
      return <Intro scene={scene} title={lesson.title} titleEn={lesson.title_en} heygenVideo={lesson.heygenVideo} />;
    case "example":
      return <ExampleCard scene={scene} />;
    case "outro":
      return <Outro scene={scene} />;
    default:
      return <BoardScene scene={scene} />;
  }
};
