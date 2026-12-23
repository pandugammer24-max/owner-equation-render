import React from "react";
import {
  AbsoluteFill,
  Img,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CardData, Segment } from "../types";
import { COLORS, MotionBackground } from "./MotionBackground";

const EASE_OUT = (t: number) => 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3);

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

function useSceneFade(durationInFrames: number) {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 9], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(
    frame,
    [Math.max(0, durationInFrames - 8), durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  return Math.min(fadeIn, fadeOut);
}

const KickerPill: React.FC<{ text?: string; fontFamily: string; frame: number; fps: number }> = ({
  text,
  fontFamily,
  frame,
  fps,
}) => {
  if (!text) return null;
  const pop = spring({ frame, fps, config: { damping: 16, stiffness: 180 } });
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 12,
        padding: "10px 22px",
        borderRadius: 999,
        backgroundColor: COLORS.accentSoft,
        border: `1px solid ${COLORS.accentBorder}`,
        marginBottom: 34,
        opacity: Math.min(1, pop),
        transform: `translateY(${interpolate(pop, [0, 1], [16, 0])}px) scale(${interpolate(pop, [0, 1], [0.92, 1])})`,
      }}
    >
      <div
        style={{
          width: 9,
          height: 9,
          borderRadius: 999,
          backgroundColor: COLORS.accent,
          boxShadow: `0 0 12px ${COLORS.accent}`,
        }}
      />
      <span
        style={{
          fontFamily,
          fontSize: 22,
          fontWeight: 700,
          letterSpacing: "0.12em",
          textTransform: "uppercase",
          color: COLORS.accent,
        }}
      >
        {text}
      </span>
    </div>
  );
};

export const TitleScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  displayFont: string;
  bodyFont: string;
}> = ({ card, durationInFrames, displayFont, bodyFont }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(durationInFrames);
  const words = card.headline.split(" ");
  const lineWidth = interpolate(frame, [10, 34], [0, 180], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });
  const subOpacity = interpolate(frame, [18, 36], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const subY = interpolate(frame, [18, 36], [18, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });

  return (
    <AbsoluteFill style={{ opacity }}>
      <MotionBackground variant="warm" />
      <AbsoluteFill
        style={{
          justifyContent: "center",
          alignItems: "center",
          padding: "0 140px",
          textAlign: "center",
        }}
      >
        <KickerPill text={card.kicker} fontFamily={bodyFont} frame={frame} fps={fps} />
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "0 24px",
            maxWidth: 1460,
          }}
        >
          {words.map((w, i) => {
            const p = spring({
              frame: Math.max(0, frame - 3 - i * 4),
              fps,
              config: { damping: 16, stiffness: 145 },
            });
            return (
              <span
                key={`${w}-${i}`}
                style={{
                  fontFamily: displayFont,
                  fontSize: words.length > 5 ? 82 : 102,
                  fontWeight: 800,
                  lineHeight: 1.08,
                  letterSpacing: "-0.03em",
                  color: COLORS.textPrimary,
                  opacity: Math.min(1, p),
                  transform: `translateY(${interpolate(p, [0, 1], [34, 0])}px)`,
                  display: "inline-block",
                }}
              >
                {w}
              </span>
            );
          })}
        </div>
        <div
          style={{
            width: lineWidth,
            height: 5,
            borderRadius: 999,
            background: `linear-gradient(90deg, ${COLORS.accent}, #FFE19C)`,
            marginTop: 38,
            boxShadow: `0 0 24px rgba(245,196,81,0.4)`,
          }}
        />
        {card.subtext ? (
          <div
            style={{
              fontFamily: bodyFont,
              fontSize: 34,
              fontWeight: 500,
              color: COLORS.textSecondary,
              marginTop: 30,
              opacity: subOpacity,
              transform: `translateY(${subY}px)`,
            }}
          >
            {card.subtext}
          </div>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const StatCounterScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  displayFont: string;
  bodyFont: string;
}> = ({ card, durationInFrames, displayFont, bodyFont }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(durationInFrames);
  const rawVal = card.value || card.headline;
  const parsed = parseAnimatedValue(rawVal);

  const countFrames = Math.min(48, Math.max(20, Math.round(durationInFrames * 0.48)));
  const progress = interpolate(frame, [4, countFrames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });
  const heroText = parsed.isNumeric
    ? formatAnimatedValue(parsed.target * progress, parsed)
    : rawVal;

  const isNeg = rawVal.trim().startsWith("-") || (card.delta || "").trim().startsWith("-");
  const heroColor = isNeg ? COLORS.negative : COLORS.accent;
  const heroPop = spring({ frame, fps, config: { damping: 14, stiffness: 150 } });
  const deltaPop = spring({ frame: Math.max(0, frame - 18), fps, config: { damping: 14, stiffness: 180 } });
  const barW = interpolate(frame, [6, countFrames + 6], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });

  return (
    <AbsoluteFill style={{ opacity }}>
      <MotionBackground variant={isNeg ? "cool" : "default"} />
      <AbsoluteFill
        style={{
          justifyContent: "center",
          alignItems: "center",
          padding: "0 140px",
          textAlign: "center",
        }}
      >
        <div
          style={{
            backgroundColor: COLORS.surface,
            border: `1px solid ${COLORS.border}`,
            borderRadius: 34,
            padding: "68px 104px",
            boxShadow: "0 36px 90px rgba(0,0,0,0.5)",
            backdropFilter: "blur(14px)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            minWidth: 920,
            transform: `scale(${interpolate(heroPop, [0, 1], [0.93, 1])})`,
          }}
        >
          <KickerPill text={card.kicker} fontFamily={bodyFont} frame={frame} fps={fps} />
          <div
            style={{
              fontFamily: displayFont,
              fontSize: heroText.length > 10 ? 112 : 156,
              fontWeight: 800,
              letterSpacing: "-0.04em",
              lineHeight: 1.0,
              fontVariantNumeric: "tabular-nums",
              color: heroColor,
              textShadow: isNeg
                ? "0 0 42px rgba(248,113,113,0.28)"
                : "0 0 42px rgba(245,196,81,0.28)",
            }}
          >
            {heroText}
          </div>
          {/* Animated accent progress bar */}
          <div
            style={{
              width: 440,
              height: 6,
              borderRadius: 999,
              backgroundColor: "rgba(255,255,255,0.08)",
              marginTop: 34,
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${barW}%`,
                height: "100%",
                borderRadius: 999,
                backgroundColor: heroColor,
              }}
            />
          </div>
          {card.value ? (
            <div
              style={{
                fontFamily: bodyFont,
                fontSize: 40,
                fontWeight: 600,
                color: COLORS.textPrimary,
                marginTop: 30,
                opacity: interpolate(frame, [10, 26], [0, 1], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                }),
              }}
            >
              {card.headline}
            </div>
          ) : null}
          {card.delta ? (
            <div
              style={{
                marginTop: 26,
                padding: "10px 26px",
                borderRadius: 999,
                backgroundColor: isNeg ? COLORS.negativeSoft : COLORS.positiveSoft,
                border: `1px solid ${isNeg ? "rgba(248,113,113,0.38)" : "rgba(74,222,128,0.38)"}`,
                color: isNeg ? COLORS.negative : COLORS.positive,
                fontFamily: bodyFont,
                fontSize: 26,
                fontWeight: 700,
                opacity: Math.min(1, deltaPop),
                transform: `scale(${interpolate(deltaPop, [0, 1], [0.85, 1])})`,
              }}
            >
              {card.delta}
            </div>
          ) : null}
          {card.source_note ? (
            <div
              style={{
                marginTop: 26,
                fontFamily: bodyFont,
                fontSize: 22,
                color: COLORS.textSecondary,
                opacity: interpolate(frame, [20, 36], [0, 0.85], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                }),
              }}
            >
              {card.source_note}
            </div>
          ) : null}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const BarChartScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  displayFont: string;
  bodyFont: string;
}> = ({ card, durationInFrames, displayFont, bodyFont }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(durationInFrames);
  const values = card.chart_values || [];
  const maxAbs = Math.max(...values.map((v) => Math.abs(v.value)), 1);
  const panelPop = spring({ frame, fps, config: { damping: 16, stiffness: 140 } });

  const colorMap: Record<string, string> = {
    accent: COLORS.accent,
    neutral: COLORS.neutralBar,
    positive: COLORS.positive,
    negative: COLORS.negative,
  };

  return (
    <AbsoluteFill style={{ opacity }}>
      <MotionBackground variant="cool" />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: "0 130px" }}>
        <div
          style={{
            width: "100%",
            maxWidth: 1560,
            backgroundColor: COLORS.surface,
            border: `1px solid ${COLORS.border}`,
            borderRadius: 34,
            padding: "62px 76px",
            boxShadow: "0 36px 90px rgba(0,0,0,0.52)",
            backdropFilter: "blur(14px)",
            transform: `translateY(${interpolate(panelPop, [0, 1], [28, 0])}px) scale(${interpolate(panelPop, [0, 1], [0.96, 1])})`,
          }}
        >
          <KickerPill text={card.kicker} fontFamily={bodyFont} frame={frame} fps={fps} />
          <div
            style={{
              fontFamily: displayFont,
              fontSize: 64,
              fontWeight: 800,
              letterSpacing: "-0.03em",
              color: COLORS.textPrimary,
              marginBottom: 52,
            }}
          >
            {card.headline}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 38 }}>
            {values.map((item, idx) => {
              const barColor = colorMap[item.color || "accent"] || COLORS.accent;
              const startF = 10 + idx * 10;
              const anim = interpolate(frame, [startF, startF + 38], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: EASE_OUT,
              });
              const targetPct = Math.max(4, (Math.abs(item.value) / maxAbs) * 100);
              const dispParsed = parseAnimatedValue(item.display || String(item.value));
              const liveLabel = dispParsed.isNumeric
                ? formatAnimatedValue(dispParsed.target * anim, dispParsed)
                : item.display || String(item.value);
              const isWinner = item.color === "positive";

              return (
                <div key={`${item.label}-${idx}`} style={{ display: "flex", alignItems: "center", gap: 32 }}>
                  <div
                    style={{
                      width: 340,
                      fontFamily: bodyFont,
                      fontSize: 34,
                      fontWeight: 600,
                      color: isWinner ? COLORS.textPrimary : COLORS.textSecondary,
                      flexShrink: 0,
                    }}
                  >
                    {item.label}
                  </div>
                  <div
                    style={{
                      flex: 1,
                      height: 68,
                      borderRadius: 16,
                      backgroundColor: "rgba(255,255,255,0.055)",
                      overflow: "hidden",
                      position: "relative",
                    }}
                  >
                    <div
                      style={{
                        width: `${targetPct * anim}%`,
                        height: "100%",
                        borderRadius: 16,
                        background: isWinner
                          ? `linear-gradient(90deg, #22C55E, ${COLORS.positive})`
                          : item.color === "accent"
                            ? `linear-gradient(90deg, #D99B26, ${COLORS.accent})`
                            : "linear-gradient(90deg, #475569, #64748B)",
                        boxShadow: isWinner
                          ? "0 0 32px rgba(74,222,128,0.35)"
                          : item.color === "accent"
                            ? "0 0 26px rgba(245,196,81,0.28)"
                            : "none",
                      }}
                    />
                  </div>
                  <div
                    style={{
                      width: 210,
                      fontFamily: displayFont,
                      fontSize: 48,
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
          {card.source_note ? (
            <div
              style={{
                marginTop: 42,
                fontFamily: bodyFont,
                fontSize: 22,
                color: COLORS.textSecondary,
                opacity: interpolate(frame, [26, 42], [0, 0.8], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                }),
              }}
            >
              {card.source_note}
            </div>
          ) : null}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const ListScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  displayFont: string;
  bodyFont: string;
}> = ({ card, durationInFrames, displayFont, bodyFont }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(durationInFrames);
  const items = (card.items || []).slice(0, 4);

  return (
    <AbsoluteFill style={{ opacity }}>
      <MotionBackground />
      <AbsoluteFill style={{ justifyContent: "center", padding: "0 160px" }}>
        <div style={{ maxWidth: 1480, margin: "0 auto", width: "100%" }}>
          <KickerPill text={card.kicker} fontFamily={bodyFont} frame={frame} fps={fps} />
          <div
            style={{
              fontFamily: displayFont,
              fontSize: 70,
              fontWeight: 800,
              letterSpacing: "-0.03em",
              color: COLORS.textPrimary,
              marginBottom: 46,
            }}
          >
            {card.headline}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            {items.map((text, idx) => {
              const p = spring({
                frame: Math.max(0, frame - 8 - idx * 12),
                fps,
                config: { damping: 15, stiffness: 150 },
              });
              return (
                <div
                  key={`${text}-${idx}`}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 30,
                    padding: "28px 36px",
                    borderRadius: 22,
                    backgroundColor: COLORS.surface,
                    border: `1px solid ${COLORS.border}`,
                    boxShadow: "0 18px 42px rgba(0,0,0,0.38)",
                    opacity: Math.min(1, p),
                    transform: `translateX(${interpolate(p, [0, 1], [-40, 0])}px)`,
                  }}
                >
                  <div
                    style={{
                      width: 60,
                      height: 60,
                      borderRadius: 16,
                      backgroundColor: COLORS.accentSoft,
                      border: `1px solid ${COLORS.accentBorder}`,
                      display: "flex",
                      justifyContent: "center",
                      alignItems: "center",
                      fontFamily: displayFont,
                      fontSize: 28,
                      fontWeight: 800,
                      color: COLORS.accent,
                      flexShrink: 0,
                    }}
                  >
                    {`0${idx + 1}`}
                  </div>
                  <div
                    style={{
                      fontFamily: bodyFont,
                      fontSize: 38,
                      fontWeight: 600,
                      color: COLORS.textPrimary,
                    }}
                  >
                    {text}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const QuoteScene: React.FC<{
  card: CardData;
  durationInFrames: number;
  displayFont: string;
  bodyFont: string;
}> = ({ card, durationInFrames, displayFont, bodyFont }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(durationInFrames);
  const words = card.headline.split(" ");
  const revealSpan = Math.min(durationInFrames * 0.55, words.length * 6);
  const step = revealSpan / Math.max(1, words.length);
  const attrPop = spring({
    frame: Math.max(0, frame - Math.round(revealSpan)),
    fps,
    config: { damping: 16, stiffness: 150 },
  });

  return (
    <AbsoluteFill style={{ opacity }}>
      <MotionBackground variant="warm" />
      <AbsoluteFill
        style={{
          justifyContent: "center",
          alignItems: "center",
          padding: "0 170px",
          textAlign: "center",
        }}
      >
        <div
          style={{
            fontFamily: displayFont,
            fontSize: 150,
            fontWeight: 800,
            lineHeight: 0.5,
            color: COLORS.accent,
            opacity: 0.55,
            marginBottom: 24,
          }}
        >
          “
        </div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "0 20px",
            maxWidth: 1420,
          }}
        >
          {words.map((w, i) => {
            const wStart = 4 + i * step;
            const prog = interpolate(frame, [wStart, wStart + 10], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: EASE_OUT,
            });
            return (
              <span
                key={`${w}-${i}`}
                style={{
                  fontFamily: displayFont,
                  fontSize: words.length > 9 ? 62 : 76,
                  fontWeight: 700,
                  lineHeight: 1.24,
                  letterSpacing: "-0.025em",
                  color: COLORS.textPrimary,
                  opacity: interpolate(prog, [0, 1], [0.14, 1]),
                  transform: `translateY(${interpolate(prog, [0, 1], [14, 0])}px)`,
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
              marginTop: 52,
              fontFamily: bodyFont,
              fontSize: 24,
              fontWeight: 700,
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              color: COLORS.accent,
              opacity: Math.min(1, attrPop),
              transform: `translateY(${interpolate(attrPop, [0, 1], [14, 0])}px)`,
            }}
          >
            — {card.attribution}
          </div>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const MediaScene: React.FC<{
  seg: Segment;
  durationInFrames: number;
  bodyFont: string;
}> = ({ seg, durationInFrames, bodyFont }) => {
  const frame = useCurrentFrame();
  const opacity = useSceneFade(durationInFrames);
  const srcPath = staticFile(`media/${seg.source || ""}`);
  const isVideo = /\.(mp4|mov|webm|mkv)$/i.test(seg.source || "");

  const zoomFrom = seg.motion === "zoom_out" ? 1.09 : 1.0;
  const zoomTo = seg.motion === "zoom_out" ? 1.01 : 1.08;
  const scale = interpolate(frame, [0, durationInFrames], [zoomFrom, zoomTo], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const panX =
    seg.motion === "zoom_out"
      ? interpolate(frame, [0, durationInFrames], [-10, 10])
      : interpolate(frame, [0, durationInFrames], [10, -10]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000", opacity, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${scale}) translateX(${panX}px)` }}>
        {isVideo ? (
          <OffthreadVideo
            src={srcPath}
            muted
            startFrom={Math.round((seg.source_start || 0) * 30)}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        ) : (
          <Img
            src={srcPath}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        )}
      </AbsoluteFill>
      {/* Subtle cinema grade + bottom legibility scrim for CapCut-style pill caption */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(7,9,13,0.18) 0%, rgba(7,9,13,0.02) 45%, rgba(7,9,13,0.68) 100%)",
        }}
      />
      {seg.tag ? (
        <div
          style={{
            position: "absolute",
            top: 48,
            left: 56,
            padding: "10px 20px",
            borderRadius: 12,
            backgroundColor: "rgba(9,12,18,0.68)",
            backdropFilter: "blur(8px)",
            border: "1px solid rgba(255,255,255,0.14)",
            fontFamily: bodyFont,
            fontSize: 22,
            fontWeight: 600,
            color: COLORS.textPrimary,
            letterSpacing: "0.02em",
          }}
        >
          {seg.tag}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
