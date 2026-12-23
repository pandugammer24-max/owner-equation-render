export interface ChartValue {
  label: string;
  value: number;
  display?: string;
  color?: "accent" | "neutral" | "positive" | "negative";
}

export interface CardData {
  template: "title" | "stat" | "chart" | "quote" | "list";
  kicker?: string;
  headline: string;
  subtext?: string;
  value?: string;
  delta?: string;
  source_note?: string;
  attribution?: string;
  items?: string[];
  chart_values?: ChartValue[];
}

export interface Segment {
  id: string;
  start: number;
  end: number;
  type: "broll" | "image" | "card";
  vo_text: string;
  source?: string | null;
  source_start?: number;
  aspect_mode?: "native" | "blur_pillarbox";
  motion?: "none" | "zoom_in" | "zoom_out" | "pan_up";
  tag?: string;
  card?: CardData;
}

export interface Storyboard {
  episode: string;
  title: string;
  duration_sec: number;
  segments: Segment[];
}

export interface WordTiming {
  word: string;
  start: number;
  end: number;
}

export interface TranscriptSegment {
  start: number;
  end: number;
  text: string;
  words?: WordTiming[];
}

export interface Transcript {
  duration_sec?: number;
  segments: TranscriptSegment[];
}

export interface VideoProps {
  storyboard: Storyboard;
  transcript: Transcript;
}
