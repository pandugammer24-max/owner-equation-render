import React from "react";
import { AbsoluteFill, Sequence, useVideoConfig } from "remotion";
import { loadFont as loadSerif } from "@remotion/google-fonts/LibreBaskerville";
import { loadFont as loadSans } from "@remotion/google-fonts/DMSans";
import { VideoProps } from "./types";
import {
  BarChartScene,
  ListScene,
  MediaScene,
  QuoteScene,
  StatCounterScene,
  TitleScene,
} from "./components/Scenes";
import { DocCaptions } from "./components/PillCaptions";
import { COLORS } from "./components/MotionBackground";

const libre = loadSerif("normal", { weights: ["400", "700"], subsets: ["latin"] });
const dmSans = loadSans("normal", { weights: ["500", "700", "800"], subsets: ["latin"] });

export const OwnerEquationVideo: React.FC<VideoProps> = ({ storyboard, transcript }) => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.paper }}>
      {storyboard.segments.map((seg) => {
        const from = Math.round(seg.start * fps);
        const endFrame = Math.round(seg.end * fps);
        const dur = Math.max(1, endFrame - from);

        return (
          <Sequence key={seg.id} from={from} durationInFrames={dur} name={seg.id}>
            {seg.type === "card" && seg.card ? (
              seg.card.template === "title" ? (
                <TitleScene
                  card={seg.card}
                  durationInFrames={dur}
                  serifFont={libre.fontFamily}
                  sansFont={dmSans.fontFamily}
                />
              ) : seg.card.template === "stat" ? (
                <StatCounterScene
                  card={seg.card}
                  durationInFrames={dur}
                  serifFont={libre.fontFamily}
                  sansFont={dmSans.fontFamily}
                />
              ) : seg.card.template === "chart" ? (
                <BarChartScene
                  card={seg.card}
                  durationInFrames={dur}
                  serifFont={libre.fontFamily}
                  sansFont={dmSans.fontFamily}
                />
              ) : seg.card.template === "list" ? (
                <ListScene
                  card={seg.card}
                  durationInFrames={dur}
                  serifFont={libre.fontFamily}
                  sansFont={dmSans.fontFamily}
                />
              ) : (
                <QuoteScene
                  card={seg.card}
                  durationInFrames={dur}
                  serifFont={libre.fontFamily}
                  sansFont={dmSans.fontFamily}
                />
              )
            ) : (
              <MediaScene seg={seg} durationInFrames={dur} sansFont={dmSans.fontFamily} />
            )}
          </Sequence>
        );
      })}

      {/* Big readable 4-5 word documentary captions — auto-hidden on paper slides */}
      <DocCaptions
        storyboard={storyboard}
        transcript={transcript}
        fontFamily={dmSans.fontFamily}
      />
    </AbsoluteFill>
  );
};
