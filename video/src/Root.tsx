import { Composition } from "remotion";
import { Lesson } from "./Lesson";
import { sampleLesson } from "./sample";
import { toFrames, totalSeconds } from "./timing";
import type { LessonProps } from "./types";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Lesson"
    component={Lesson}
    width={1920}
    height={1080}
    fps={sampleLesson.fps}
    durationInFrames={toFrames(totalSeconds(sampleLesson.scenes), sampleLesson.fps)}
    defaultProps={sampleLesson}
    calculateMetadata={({ props }: { props: LessonProps }) => ({
      fps: props.fps,
      durationInFrames: toFrames(totalSeconds(props.scenes), props.fps),
    })}
  />
);
