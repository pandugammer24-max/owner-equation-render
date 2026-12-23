import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

export const COLORS = {
  bg: "#07090D",
  surface: "rgba(20, 26, 36, 0.78)",
  border: "rgba(255, 255, 255, 0.09)",
  textPrimary: "#F7F8FA",
  textSecondary: "#9AA5B8",
  accent: "#F5C451",
  accentSoft: "rgba(245, 196, 81, 0.14)",
  accentBorder: "rgba(245, 196, 81, 0.35)",
  positive: "#4ADE80",
  positiveSoft: "rgba(74, 222, 128, 0.14)",
  negative: "#F87171",
  negativeSoft: "rgba(248, 113, 113, 0.14)",
  neutralBar: "#64748B",
};

export const MotionBackground: React.FC<{ variant?: "default" | "warm" | "cool" }> = ({
  variant = "default",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const orb1X = 18 + Math.sin(t * 0.25) * 6;
  const orb1Y = 24 + Math.cos(t * 0.22) * 5;
  const orb2X = 82 + Math.cos(t * 0.19) * 6;
  const orb2Y = 76 + Math.sin(t * 0.23) * 5;
  const gridShift = (frame * 0.22) % 64;

  const orb1Color =
    variant === "warm"
      ? "rgba(245, 196, 81, 0.13)"
      : variant === "cool"
        ? "rgba(96, 165, 250, 0.11)"
        : "rgba(245, 196, 81, 0.09)";

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg, overflow: "hidden" }}>
      {/* Soft drifting ambient radial glows */}
      <div
        style={{
          position: "absolute",
          inset: -200,
          background: `radial-gradient(circle at ${orb1X}% ${orb1Y}%, ${orb1Color} 0%, transparent 46%),
                       radial-gradient(circle at ${orb2X}% ${orb2Y}%, rgba(56, 102, 180, 0.10) 0%, transparent 48%),
                       linear-gradient(160deg, #090C12 0%, #0D121B 52%, #07090D 100%)`,
        }}
      />
      {/* Ultra-clean drifting architectural hairline grid */}
      <div
        style={{
          position: "absolute",
          inset: -64,
          backgroundImage:
            "linear-gradient(to right, rgba(255,255,255,0.028) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.028) 1px, transparent 1px)",
          backgroundSize: "64px 64px",
          backgroundPosition: `${gridShift}px ${gridShift}px`,
          maskImage:
            "radial-gradient(ellipse 80% 72% at 50% 48%, rgba(0,0,0,0.9) 25%, rgba(0,0,0,0.08) 100%)",
          WebkitMaskImage:
            "radial-gradient(ellipse 80% 72% at 50% 48%, rgba(0,0,0,0.9) 25%, rgba(0,0,0,0.08) 100%)",
        }}
      />
      {/* Subtle top hairline shimmer */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 3,
          background: `linear-gradient(90deg, transparent 0%, ${COLORS.accent} 35%, ${COLORS.accent} 65%, transparent 100%)`,
          opacity: 0.72,
        }}
      />
      {/* Soft edge vignette */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse 95% 90% at 50% 50%, transparent 55%, rgba(0,0,0,0.52) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
