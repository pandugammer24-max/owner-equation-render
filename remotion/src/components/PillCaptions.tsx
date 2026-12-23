import React, { useMemo } from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Storyboard, Transcript, WordTiming } from "../types";
import { COLORS } from "./MotionBackground";

interface CaptionLine {
  start: number;
  end: number;
  words: WordTiming[];
}

// Big readable 4-5 word documentary captions (single line, clean breaks).
function buildDocCaptionLines(transcript: Transcript): CaptionLine[] {
  const allWords: WordTiming[] = [];
  for (const seg of transcript.segments || []) {
    if (seg.words && seg.words.length > 0) {
      allWords.push(...seg.words);
    }
  }
  const lines: CaptionLine[] = [];
  let cur: WordTiming[] = [];
  for (const w of allWords) {
    if (cur.length > 0) {
      const gap = w.start - cur[cur.length - 1].end;
      const curText = cur.map((x) => x.word).join(" ");
      const candLen = curText.length + 1 + w.word.length;
      const prevEndsSentence = /[.?!]$/.test(cur[cur.length - 1].word);
      if (cur.length >= 5 || candLen > 34 || gap > 0.42 || prevEndsSentence) {
        lines.push({
          start: cur[0].start,
          end: Math.max(cur[0].start + 0.35, cur[cur.length - 1].end + 0.14),
          words: cur,
        });
        cur = [];
      }
    }
    cur.push(w);
  }
  if (cur.length > 0) {
    lines.push({
      start: cur[0].start,
      end: Math.max(cur[0].start + 0.35, cur[cur.length - 1].end + 0.2),
      words: cur,
    });
  }
  return lines;
}

export const DocCaptions: React.FC<{
  storyboard: Storyboard;
  transcript: Transcript;
  fontFamily: string;
}> = ({ storyboard, transcript, fontFamily }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  const lines = useMemo(() => buildDocCaptionLines(transcript), [transcript]);

  // AUTO-HIDE on full-screen editorial paper cards (zero duplicate text!).
  const activeSeg = storyboard.segments.find((s) => sec >= s.start && sec < s.end);
  if (!activeSeg || activeSeg.type === "card") {
    return null;
  }

  const line = lines.find((l) => sec >= l.start && sec <= l.end);
  if (!line) {
    return null;
  }

  const totalChars = line.words.map((w) => w.word).join(" ").length;
  // Generous 64px default, gently scales only on long 5-word lines so it stays one crisp line.
  const fontSize = totalChars > 29 ? 56 : totalChars > 24 ? 60 : 64;

  const fadeIn = interpolate(sec, [line.start, line.start + 0.08], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(sec, [line.end - 0.08, line.end], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const riseY = interpolate(sec, [line.start, line.start + 0.1], [8, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        right: 60,
        bottom: 84,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        opacity: Math.min(fadeIn, fadeOut),
        transform: `translateY(${riseY}px)`,
      }}
    >
      <div
        style={{
          display: "inline-flex",
          alignItems: "baseline",
          justifyContent: "center",
          gap: 18,
          whiteSpace: "nowrap",
        }}
      >
        {line.words.map((w, i) => {
          const isActive = sec >= w.start - 0.02 && sec < w.end + 0.06;
          return (
            <span
              key={`${w.word}-${i}`}
              style={{
                fontFamily,
                fontSize,
                fontWeight: 800,
                letterSpacing: "-0.02em",
                color: isActive ? COLORS.marker : COLORS.white,
                // Crisp real YouTube documentary stroke + shadow (zero dim box!)
                WebkitTextStroke: "8px rgba(10, 10, 10, 0.88)",
                paintOrder: "stroke fill",
                textShadow: "0 4px 18px rgba(0, 0, 0, 0.65)",
                display: "inline-block",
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
