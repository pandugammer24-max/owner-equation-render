import React from "react";
import { AbsoluteFill } from "remotion";

// Real print-grade editorial palette (Vox / WSJ / Economist) — ZERO dark navy, ZERO neon glow, ZERO grid.
export const COLORS = {
  paper: "#F3EFE6",
  paperAlt: "#E7E1D4",
  rule: "#C8C0B1",
  ruleStrong: "#161513",
  ink: "#161513",
  inkMuted: "#5C574F",
  crimson: "#B83227",
  forest: "#1E6B45",
  marker: "#F2C94C",
  markerSoft: "#E8B931",
  barNeutral: "#9A9488",
  white: "#FFFFFF",
};

// Lightweight tactile archival paper surface (NO animated blur/orbs/grid -> renders 3x faster!).
export const PaperBackground: React.FC<{ variant?: "default" | "alt" }> = ({
  variant = "default",
}) => {
  const base = variant === "alt" ? COLORS.paperAlt : COLORS.paper;
  return (
    <AbsoluteFill style={{ backgroundColor: base, overflow: "hidden" }}>
      {/* Subtle flat paper edge warmth — zero glow, zero SaaS grid */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse 110% 100% at 50% 45%, rgba(255,255,255,0.28) 0%, rgba(160,148,124,0.14) 100%)",
        }}
      />
      {/* Ultra-light tactile SVG paper grain */}
      <svg
        width="100%"
        height="100%"
        style={{ position: "absolute", inset: 0, opacity: 0.045, pointerEvents: "none" }}
      >
        <filter id="paperGrain">
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.82"
            numOctaves="2"
            stitchTiles="stitch"
          />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#paperGrain)" />
      </svg>
    </AbsoluteFill>
  );
};
