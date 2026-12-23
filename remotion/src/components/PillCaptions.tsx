import React, { useMemo } from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Storyboard, Transcript, WordTiming } from "../types";
import { COLORS } from "./MotionBackground";

interface CaptionPill {
  start: number;
  end: number;
  words: WordTiming[];
}

function buildSingleLinePills(transcript: Transcript): CaptionPill[] {
  const allWords: WordTiming[] = [];
  for (const seg of transcript.segments || []) {
    if (seg.words && seg.words.length > 0) {
      allWords.push(...seg.words);
    }
  }
  const pills: CaptionPill[] = [];
  let cur: WordTiming[] = [];
  for (const w of allWords) {
    if (cur.length > 0) {
      const gap = w.start - cur[cur.length - 1].end;
      const curText = cur.map((x) => x.word).join(" ");
      const candLen = curText.length + 1 + w.word.length;
      const prevEndsPunct = /[.,?!;:]$/.test(cur[cur.length - 1].word);
      if (cur.length >= 4 || candLen > 24 || gap > 0.35 || prevEndsPunct) {
        pills.push({
          start: cur[0].start,
          end: Math.max(cur[0].start + 0.25, cur[cur.length - 1].end + 0.12),
          words: cur,
        });
        cur = [];
      }
    }
    cur.push(w);
  }
  if (cur.length > 0) {
    pills.push({
      start: cur[0].start,
      end: Math.max(cur[0].start + 0.25, cur[cur.length - 1].end + 0.18),
      words: cur,
    });
  }
  return pills;
}

export const PillCaptions: React.FC<{
  storyboard: Storyboard;
  transcript: Transcript;
  fontFamily: string;
}> = ({ storyboard, transcript, fontFamily }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  const pills = useMemo(() => buildSingleLinePills(transcript), [transcript]);

  // AUTO-HIDE on every full-screen motion graphic card (zero duplicate text clutter!).
  const activeSeg = storyboard.segments.find((s) => sec >= s.start && sec < s.end);
  if (!activeSeg || activeSeg.type === "card") {
    return null;
  }

  const pill = pills.find((p) => sec >= p.start && sec <= p.end);
  if (!pill) {
    return null;
  }

  const pillFrame = Math.max(0, Math.round((sec - pill.start) * fps));
  const enter = spring({
    frame: pillFrame,
    fps,
    config: { damping: 14, stiffness: 220, mass: 0.7 },
  });
  const fadeOut = interpolate(sec, [pill.end - 0.1, pill.end], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const scale = interpolate(enter, [0, 1], [0.88, 1]);
  const translateY = interpolate(enter, [0, 1], [14, 0]);

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 68,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        opacity: Math.min(1, enter) * fadeOut,
        transform: `translateY(${translateY}px) scale(${scale})`,
      }}
    >
      <div
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 14,
          padding: "14px 30px",
          borderRadius: 20,
          backgroundColor: "rgba(9, 12, 18, 0.80)",
          backdropFilter: "blur(12px)",
          border: "1px solid rgba(255, 255, 255, 0.14)",
          boxShadow: "0 18px 44px rgba(0, 0, 0, 0.55)",
          whiteSpace: "nowrap",
        }}
      >
        {pill.words.map((w, i) => {
          const isActive = sec >= w.start - 0.02 && sec < w.end + 0.06;
          const isPast = sec >= w.end + 0.06;
          return (
            <span
              key={`${w.word}-${i}`}
              style={{
                fontFamily,
                fontSize: 44,
                fontWeight: 800,
                letterSpacing: "-0.02em",
                color: isActive
                  ? COLORS.accent
                  : isPast
                    ? "rgba(247, 248, 250, 0.94)"
                    : "rgba(247, 248, 250, 0.72)",
                transform: isActive ? "scale(1.07)" : "scale(1)",
                display: "inline-block",
                textShadow: isActive
                  ? "0 0 24px rgba(245, 196, 81, 0.42)"
                  : "0 2px 10px rgba(0,0,0,0.4)",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
