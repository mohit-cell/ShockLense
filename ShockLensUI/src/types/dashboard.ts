export type TrendPoint = {
  date: string;
  label: string;
  impact: number;
  benchmark: number;
  pulse: number;
};

export type Company = {
  ticker: string;
  name: string;
  impactScore: number;
  dailyMove: number;
  weeklyMove: number;
  correlation: number;
  beta: number;
  sentiment: string;
  marketCap: string;
  influence: string;
  trend: TrendPoint[];
};

export type Sector = {
  id: string;
  name: string;
  etf: string;
  impactScore: number;
  dailyMove: number;
  weeklyMove: number;
  volatility: number;
  momentum: number;
  dominantMacro: string;
  narrative: string;
  companies: Company[];
  trend: TrendPoint[];
};

export type MacroIndicator = {
  id: string;
  label: string;
  value: string;
  change: number;
  tone: string;
  trend: TrendPoint[];
};

export type SummaryMetric = {
  label: string;
  value: string;
  changeLabel: string;
  accent: string;
};

export type EventPulse = {
  date: string;
  title: string;
  type: string;
  region: string;
  severity: number;
  synopsis: string;
};

export type HeatmapItem = {
  id: string;
  label: string;
  type: "sector" | "company" | "macro";
};

export type NetworkNode = {
  id: string;
  label: string;
  type: "sector" | "company" | "macro";
  sector?: string;
  x: number;
  y: number;
  strength: number;
};

export type NetworkEdge = {
  source: string;
  target: string;
  weight: number;
  sign: "positive" | "negative";
};

export type StatusSignal = {
  label: string;
  value: string;
  detail: string;
};

export type TimeRange = "7D" | "30D" | "90D";
export type TrendMode = "sector" | "company" | "macro";
