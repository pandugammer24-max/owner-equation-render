import React from "react";
import { Composition } from "remotion";
import { OwnerEquationVideo } from "./OwnerEquationVideo";
import { VideoProps } from "./types";
import defaultStoryboard from "../public/storyboard.json";
import defaultTranscript from "../public/transcript.json";

export const RemotionRoot: React.FC = () => {
  const fps = 30;
  const durationInFrames = Math.max(
    1,
    Math.ceil((defaultStoryboard as VideoProps["storyboard"]).duration_sec * fps)
  );

  return (
    <>
      <Composition
        id="OwnerEquation"
        component={OwnerEquationVideo}
        width={1920}
        height={1080}
        fps={fps}
        durationInFrames={durationInFrames}
        defaultProps={{
          storyboard: defaultStoryboard as VideoProps["storyboard"],
          transcript: defaultTranscript as VideoProps["transcript"],
        }}
      />
    </>
  );
};
