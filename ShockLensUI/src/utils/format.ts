export const formatSignedPercent = (value: number) =>
  `${value >= 0 ? "+" : ""}${value.toFixed(1)}%`;

export const formatImpact = (value: number) => `${Math.round(value)}/100`;

export const clamp = (value: number, min: number, max: number) =>
  Math.max(min, Math.min(max, value));

export const rangeWindow = (range: "7D" | "30D" | "90D") => {
  if (range === "7D") return 4;
  if (range === "30D") return 8;
  return 12;
};

export const toPercentLabel = (value: number) => `${Math.round(value * 100)}%`;
