import React from "react";
import { AbsoluteFill, Sequence, useVideoConfig } from "remotion";
import { loadFont as loadPoppins } from "@remotion/google-fonts/Poppins";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { VideoProps } from "./types";
import {
  BarChartScene,
  ListScene,
  MediaScene,
  QuoteScene,
  StatCounterScene,
  TitleScene,
} from "./components/Scenes";
import { PillCaptions } from "./components/PillCaptions";
import { COLORS } from "./components/MotionBackground";

const poppins = loadPoppins("normal", { weights: ["600", "700", "800"], subsets: ["latin"] });
const inter = loadInter("normal", { weights: ["400", "500", "600", "700"], subsets: ["latin"] });

export const OwnerEquationVideo: React.FC<VideoProps> = ({ storyboard, transcript }) => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg }}>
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
                  displayFont={poppins.fontFamily}
                  bodyFont={inter.fontFamily}
                />
              ) : seg.card.template === "stat" ? (
                <StatCounterScene
                  card={seg.card}
                  durationInFrames={dur}
                  displayFont={poppins.fontFamily}
                  bodyFont={inter.fontFamily}
                />
              ) : seg.card.template === "chart" ? (
                <BarChartScene
                  card={seg.card}
                  durationInFrames={dur}
                  displayFont={poppins.fontFamily}
                  bodyFont={inter.fontFamily}
                />
              ) : seg.card.template === "list" ? (
                <ListScene
                  card={seg.card}
                  durationInFrames={dur}
                  displayFont={poppins.fontFamily}
                  bodyFont={inter.fontFamily}
                />
              ) : (
                <QuoteScene
                  card={seg.card}
                  durationInFrames={dur}
                  displayFont={poppins.fontFamily}
                  bodyFont={inter.fontFamily}
                />
              )
            ) : (
              <MediaScene seg={seg} durationInFrames={dur} bodyFont={inter.fontFamily} />
            )}
          </Sequence>
        );
      })}

      {/* CapCut-style single-line glass pill captions — AUTO-HIDDEN on all cards */}
      <PillCaptions
        storyboard={storyboard}
        transcript={transcript}
        fontFamily={poppins.fontFamily}
      />
    </AbsoluteFill>
  );
};
