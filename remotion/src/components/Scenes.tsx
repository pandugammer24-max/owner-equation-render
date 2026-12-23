import React from "react";
import {
  AbsoluteFill,
  Img,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CardData, Segment } from "../types";
import { COLORS, PaperBackground } from "./MotionBackground";

const EASE_OUT_CUBIC = (t: number) => 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3);
const EASE_OUT_QUART = (t: number) => 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 4);

function parseAnimatedValue(raw: string): {
  prefix: string;
  target: number;
  suffix: string;
  decimals: number;
  hasCommas: boolean;
  isNumeric: boolean;
} {
  const m = raw.match(/^([^0-9\-+]*?)([+-]?\d[\d,]*(?:\.\d+)?)(.*)$/);
  if (!m) {
    return { prefix: "", target: 0, suffix: "", decimals: 0, hasCommas: false, isNumeric: false };
  }
  const numStr = m[2];
  const hasCommas = numStr.includes(",");
  const cleanNum = numStr.replace(/,/g, "");
  const decimals = cleanNum.includes(".") ? cleanNum.split(".")[1].length : 0;
  const target = parseFloat(cleanNum);
  return {
    prefix: m[1],
    target: Number.isFinite(target) ? target : 0,
    suffix: m[3],
    decimals,
    hasCommas,
    isNumeric: Number.isFinite(target),
  };
}

function formatAnimatedValue(
  val: number,
  meta: { prefix: string; suffix: string; decimals: number; hasCommas: boolean }
): string {
  const fixed = val.toFixed(meta.decimals);
  const [intPart, decPart] = fixed.split(".");
  const formattedInt = meta.hasCommas
    ? intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ",")
    : intPart;
  return `${meta.prefix}${formattedInt}${decPart !== undefined ? `.${decPart}` : ""}${meta.suffix}`;
}

function useSlideFade(durationInFrames: number) {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 7], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(
    frame,
    [Math.max(0, durationInFrames - 6), durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  return Math.min(fadeIn, fadeOut);
}

// Magazine masthead hairline header (zero pill badge!).
const MastheadBar: React.FC<{
  section?: string;
  sansFont: string;
  accentColor?: string;
}> = ({ section, sansFont, accentColor = COLORS.crimson }) => (
  <div style={{ marginBottom: 46 }}>
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        paddingBottom: 14,
        borderBottom: `2px solid ${COLORS.ruleStrong}`,
      }}
    >
      <span
        style={{
          fontFamily: sansFont,
          fontSize: 20,
          fontWeight: 700,
          letterSpacing: "0.14em",
          textTransform: "uppercase",
          color: COLORS.ink,
        }}
      >
        The Owner Equation
      </span>
      {section ? (
        <span
          style={{
            fontFamily: sansFont,
            fontSize: 20,
            fontWeight: 800,
            letterSpacing: "0.14em",
            textTransform: "uppercase",
            color: accentColor,
          }}
        >
          {section}
        </span>
      ) : null}
    </div>
  </div>
);

export const TitleScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  serifFont: string;
  sansFont: string;
}> = ({ card, durationInFrames, serifFont, sansFont }) => {
  const frame = useCurrentFrame();
  const opacity = useSlideFade(durationInFrames);

  const headProg = interpolate(frame, [2, 24], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT_QUART,
  });
  const markerW = interpolate(frame, [16, 40], [0, 260], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT_CUBIC,
  });
  const subProg = interpolate(frame, [18, 34], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT_CUBIC,
  });

  return (
    <AbsoluteFill style={{ opacity }}>
      <PaperBackground />
      <AbsoluteFill style={{ padding: "82px 128px 92px", justifyContent: "space-between" }}>
        <MastheadBar section={card.kicker} sansFont={sansFont} />

        {/* Asymmetric left-aligned magazine opener */}
        <div style={{ maxWidth: 1460 }}>
          <div style={{ overflow: "hidden", paddingBottom: 20 }}>
            <div
              style={{
                fontFamily: serifFont,
                fontSize: card.headline.length > 26 ? 88 : 108,
                fontWeight: 700,
                lineHeight: 1.06,
                letterSpacing: "-0.025em",
                color: COLORS.ink,
                transform: `translateY(${interpolate(headProg, [0, 1], [110, 0])}px)`,
              }}
            >
              {card.headline}
            </div>
          </div>

          {/* Flat yellow editorial highlighter underline swipe (ZERO neon glow) */}
          <div
            style={{
              width: markerW,
              height: 12,
              backgroundColor: COLORS.markerSoft,
              marginTop: 22,
            }}
          />

          {card.subtext ? (
            <div
              style={{
                fontFamily: sansFont,
                fontSize: 38,
                fontWeight: 500,
                color: COLORS.inkMuted,
                marginTop: 32,
                opacity: subProg,
                transform: `translateY(${interpolate(subProg, [0, 1], [16, 0])}px)`,
              }}
            >
              {card.subtext}
            </div>
          ) : null}
        </div>

        {/* Crisp flat ink footer bar */}
        <div style={{ height: 6, width: "100%", backgroundColor: COLORS.ruleStrong }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const StatCounterScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  serifFont: string;
  sansFont: string;
}> = ({ card, durationInFrames, serifFont, sansFont }) => {
  const frame = useCurrentFrame();
  const opacity = useSlideFade(durationInFrames);
  const rawVal = card.value || card.headline;
  const parsed = parseAnimatedValue(rawVal);

  const countFrames = Math.min(44, Math.max(18, Math.round(durationInFrames * 0.45)));
  const progress = interpolate(frame, [4, countFrames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT_CUBIC,
  });
  const heroText = parsed.isNumeric
    ? formatAnimatedValue(parsed.target * progress, parsed)
    : rawVal;

  const isNeg = rawVal.trim().startsWith("-") || (card.delta || "").trim().startsWith("-");
  const isPos = rawVal.trim().startsWith("+") || card.kicker?.toUpperCase().includes("RETURN");
  const accent = isNeg ? COLORS.crimson : isPos ? COLORS.forest : COLORS.ink;

  const barPct = interpolate(frame, [6, countFrames + 6], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT_CUBIC,
  });
  const labelProg = interpolate(frame, [10, 26], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT_CUBIC,
  });

  return (
    <AbsoluteFill style={{ opacity }}>
      <PaperBackground />
      <AbsoluteFill style={{ padding: "82px 128px 86px", justifyContent: "space-between" }}>
        <MastheadBar
          section={card.kicker}
          sansFont={sansFont}
          accentColor={isNeg ? COLORS.crimson : COLORS.inkMuted}
        />

        {/* Open full-frame WSJ / Economist print figure — NO BOX, NO GLOW */}
        <div style={{ maxWidth: 1520 }}>
          <div
            style={{
              fontFamily: sansFont,
              fontSize: heroText.length > 10 ? 142 : 198,
              fontWeight: 800,
              letterSpacing: "-0.045em",
              lineHeight: 0.96,
              fontVariantNumeric: "tabular-nums",
              color: accent,
            }}
          >
            {heroText}
          </div>

          {/* Sharp flat print rule progress bar */}
          <div
            style={{
              width: "100%",
              maxWidth: 780,
              height: 8,
              backgroundColor: COLORS.paperAlt,
              marginTop: 42,
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${barPct}%`,
                height: "100%",
                backgroundColor: isNeg ? COLORS.crimson : isPos ? COLORS.forest : COLORS.markerSoft,
              }}
            />
          </div>

          {card.value ? (
            <div
              style={{
                fontFamily: serifFont,
                fontSize: 54,
                fontWeight: 700,
                color: COLORS.ink,
                marginTop: 34,
                opacity: labelProg,
                transform: `translateY(${interpolate(labelProg, [0, 1], [16, 0])}px)`,
              }}
            >
              {card.headline}
            </div>
          ) : null}

          {card.delta ? (
            <div
              style={{
                display: "inline-block",
                marginTop: 28,
                padding: "10px 22px",
                backgroundColor: isNeg ? COLORS.crimson : COLORS.forest,
                color: COLORS.paper,
                fontFamily: sansFont,
                fontSize: 26,
                fontWeight: 700,
                letterSpacing: "0.02em",
                opacity: interpolate(frame, [16, 30], [0, 1], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                }),
              }}
            >
              {card.delta}
            </div>
          ) : null}
        </div>

        <div
          style={{
            borderTop: `1px solid ${COLORS.rule}`,
            paddingTop: 18,
            fontFamily: sansFont,
            fontSize: 22,
            color: COLORS.inkMuted,
            minHeight: 34,
          }}
        >
          {card.source_note || "The Owner Equation · Illustrative breakdown"}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const BarChartScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  serifFont: string;
  sansFont: string;
}> = ({ card, durationInFrames, serifFont, sansFont }) => {
  const frame = useCurrentFrame();
  const opacity = useSlideFade(durationInFrames);
  const values = card.chart_values || [];
  const maxAbs = Math.max(...values.map((v) => Math.abs(v.value)), 1);

  const colorMap: Record<string, string> = {
    accent: COLORS.ink,
    neutral: COLORS.barNeutral,
    positive: COLORS.forest,
    negative: COLORS.crimson,
  };

  return (
    <AbsoluteFill style={{ opacity }}>
      <PaperBackground />
      <AbsoluteFill style={{ padding: "82px 128px 84px", justifyContent: "space-between" }}>
        <div>
          <MastheadBar section={card.kicker} sansFont={sansFont} accentColor={COLORS.inkMuted} />
          <div
            style={{
              fontFamily: serifFont,
              fontSize: 64,
              fontWeight: 700,
              letterSpacing: "-0.02em",
              color: COLORS.ink,
              marginBottom: 14,
            }}
          >
            {card.headline}
          </div>
          {card.source_note ? (
            <div style={{ fontFamily: sansFont, fontSize: 26, color: COLORS.inkMuted }}>
              {card.source_note}
            </div>
          ) : null}
        </div>

        {/* True FT / WSJ axis-based flat print bar chart — ZERO rounded SaaS boxes */}
        <div style={{ position: "relative", paddingLeft: 0, marginTop: 24, marginBottom: 24 }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 48 }}>
            {values.map((item, idx) => {
              const barColor = colorMap[item.color || "accent"] || COLORS.ink;
              const startF = 8 + idx * 10;
              const anim = interpolate(frame, [startF, startF + 38], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: EASE_OUT_CUBIC,
              });
              const targetPct = Math.max(4, (Math.abs(item.value) / maxAbs) * 100);
              const dispParsed = parseAnimatedValue(item.display || String(item.value));
              const liveLabel = dispParsed.isNumeric
                ? formatAnimatedValue(dispParsed.target * anim, dispParsed)
                : item.display || String(item.value);

              return (
                <div
                  key={`${item.label}-${idx}`}
                  style={{ display: "flex", alignItems: "center", gap: 32 }}
                >
                  <div
                    style={{
                      width: 340,
                      fontFamily: sansFont,
                      fontSize: 34,
                      fontWeight: 700,
                      color: item.color === "neutral" ? COLORS.inkMuted : COLORS.ink,
                      flexShrink: 0,
                    }}
                  >
                    {item.label}
                  </div>
                  <div
                    style={{
                      flex: 1,
                      height: 82,
                      borderLeft: `3px solid ${COLORS.ruleStrong}`,
                      backgroundColor: COLORS.paperAlt,
                      position: "relative",
                    }}
                  >
                    {/* Subtle print tick marks */}
                    <div
                      style={{
                        position: "absolute",
                        left: "50%",
                        top: 0,
                        bottom: 0,
                        width: 1,
                        backgroundColor: COLORS.rule,
                      }}
                    />
                    <div
                      style={{
                        width: `${targetPct * anim}%`,
                        height: "100%",
                        backgroundColor: barColor,
                        position: "relative",
                      }}
                    />
                  </div>
                  <div
                    style={{
                      width: 210,
                      fontFamily: sansFont,
                      fontSize: 52,
                      fontWeight: 800,
                      fontVariantNumeric: "tabular-nums",
                      color: barColor,
                      textAlign: "right",
                      flexShrink: 0,
                    }}
                  >
                    {liveLabel}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div
          style={{
            borderTop: `1px solid ${COLORS.rule}`,
            paddingTop: 18,
            display: "flex",
            justifyContent: "space-between",
            fontFamily: sansFont,
            fontSize: 22,
            color: COLORS.inkMuted,
          }}
        >
          <span>Source: Hypothetical illustrative math</span>
          <span>THE OWNER EQUATION</span>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const ListScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  serifFont: string;
  sansFont: string;
}> = ({ card, durationInFrames, serifFont, sansFont }) => {
  const frame = useCurrentFrame();
  const opacity = useSlideFade(durationInFrames);
  const items = (card.items || []).slice(0, 4);

  return (
    <AbsoluteFill style={{ opacity }}>
      <PaperBackground />
      <AbsoluteFill style={{ padding: "82px 128px 86px", justifyContent: "space-between" }}>
        <div>
          <MastheadBar section={card.kicker} sansFont={sansFont} />
          <div
            style={{
              fontFamily: serifFont,
              fontSize: 78,
              fontWeight: 700,
              letterSpacing: "-0.025em",
              color: COLORS.ink,
              marginBottom: 42,
            }}
          >
            {card.headline}
          </div>

          {/* Pure editorial hairline-divided rows — ZERO boxes, ZERO rounded squares */}
          <div style={{ borderTop: `3px solid ${COLORS.ruleStrong}` }}>
            {items.map((text, idx) => {
              const p = interpolate(frame, [8 + idx * 10, 24 + idx * 10], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: EASE_OUT_QUART,
              });
              return (
                <div
                  key={`${text}-${idx}`}
                  style={{
                    display: "flex",
                    alignItems: "baseline",
                    gap: 48,
                    padding: "40px 0",
                    borderBottom: `1px solid ${COLORS.rule}`,
                    overflow: "hidden",
                    opacity: p,
                    transform: `translateY(${interpolate(p, [0, 1], [24, 0])}px)`,
                  }}
                >
                  <div
                    style={{
                      fontFamily: serifFont,
                      fontSize: 54,
                      fontWeight: 700,
                      color: COLORS.crimson,
                      width: 96,
                      flexShrink: 0,
                    }}
                  >
                    {`0${idx + 1}.`}
                  </div>
                  <div
                    style={{
                      fontFamily: sansFont,
                      fontSize: 48,
                      fontWeight: 700,
                      letterSpacing: "-0.015em",
                      color: COLORS.ink,
                    }}
                  >
                    {text}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div style={{ height: 4, width: 120, backgroundColor: COLORS.markerSoft }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const QuoteScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  serifFont: string;
  sansFont: string;
}> = ({ card, durationInFrames, serifFont, sansFont }) => {
  const frame = useCurrentFrame();
  const opacity = useSlideFade(durationInFrames);
  const words = card.headline.split(" ");
  const revealSpan = Math.min(durationInFrames * 0.55, words.length * 6);
  const step = revealSpan / Math.max(1, words.length);
  const attrProg = interpolate(frame, [revealSpan, revealSpan + 14], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT_CUBIC,
  });

  return (
    <AbsoluteFill style={{ opacity }}>
      <PaperBackground variant="alt" />
      <AbsoluteFill style={{ padding: "82px 136px 96px", justifyContent: "space-between" }}>
        <MastheadBar section="PRINCIPLE" sansFont={sansFont} accentColor={COLORS.inkMuted} />

        {/* Classic NYT / Economist left-ruled editorial pull quote */}
        <div
          style={{
            borderLeft: `8px solid ${COLORS.crimson}`,
            paddingLeft: 62,
            maxWidth: 1460,
          }}
        >
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0 20px" }}>
            {words.map((w, i) => {
              const wStart = 4 + i * step;
              const prog = interpolate(frame, [wStart, wStart + 10], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: EASE_OUT_CUBIC,
              });
              return (
                <span
                  key={`${w}-${i}`}
                  style={{
                    fontFamily: serifFont,
                    fontSize: words.length > 9 ? 62 : 76,
                    fontWeight: 700,
                    lineHeight: 1.24,
                    letterSpacing: "-0.02em",
                    color: COLORS.ink,
                    opacity: interpolate(prog, [0, 1], [0.14, 1]),
                    display: "inline-block",
                  }}
                >
                  {w}
                </span>
              );
            })}
          </div>
          {card.attribution ? (
            <div
              style={{
                marginTop: 46,
                fontFamily: sansFont,
                fontSize: 24,
                fontWeight: 700,
                letterSpacing: "0.14em",
                textTransform: "uppercase",
                color: COLORS.inkMuted,
                opacity: attrProg,
              }}
            >
              — {card.attribution}
            </div>
          ) : null}
        </div>

        <div style={{ height: 2, width: "100%", backgroundColor: COLORS.rule }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const MediaScene: React.FC<{
  seg: Segment;
  durationInFrames: number;
  sansFont: string;
}> = ({ seg, durationInFrames, sansFont }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSlideFade(durationInFrames);
  const srcPath = staticFile(`media/${seg.source || ""}`);
  const isVideo = /\.(mp4|mov|webm|mkv)$/i.test(seg.source || "");

  const zoomFrom = seg.motion === "zoom_out" ? 1.07 : 1.0;
  const zoomTo = seg.motion === "zoom_out" ? 1.0 : 1.07;
  const scale = interpolate(frame, [0, durationInFrames], [zoomFrom, zoomTo], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#000", opacity, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${scale})` }}>
        {isVideo ? (
          <OffthreadVideo
            src={srcPath}
            muted
            startFrom={Math.round((seg.source_start || 0) * fps)}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        ) : (
          <Img
            src={srcPath}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        )}
      </AbsoluteFill>
      {/* Natural subtle bottom legibility scrim ONLY (keeps real photo color untouched!) */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(0,0,0,0.28) 0%, rgba(0,0,0,0) 24%, rgba(0,0,0,0) 64%, rgba(0,0,0,0.62) 100%)",
        }}
      />
      {/* Clean bare documentary slug — NO rounded SaaS pill box */}
      {seg.tag ? (
        <div
          style={{
            position: "absolute",
            top: 52,
            left: 60,
            display: "flex",
            alignItems: "center",
            gap: 16,
            paddingLeft: 18,
            borderLeft: `5px solid ${COLORS.marker}`,
          }}
        >
          <span
            style={{
              fontFamily: sansFont,
              fontSize: 30,
              fontWeight: 700,
              letterSpacing: "0.02em",
              color: COLORS.white,
              textShadow: "0 2px 14px rgba(0,0,0,0.75)",
            }}
          >
            {seg.tag}
          </span>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
