type ScaledPoint = {
  x: number;
  y: number;
};

export const buildScaledPoints = (
  values: number[],
  width: number,
  height: number,
  paddingX = 24,
  paddingY = 20
): ScaledPoint[] => {
  if (!values.length) {
    return [];
  }

  const min = Math.min(...values);
  const max = Math.max(...values);
  const xStep = values.length === 1 ? 0 : (width - paddingX * 2) / (values.length - 1);
  const yScale = max === min ? 1 : (height - paddingY * 2) / (max - min);

  return values.map((value, index) => ({
    x: paddingX + index * xStep,
    y: height - paddingY - (value - min) * yScale
  }));
};

export const linePath = (points: ScaledPoint[]) =>
  points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x.toFixed(2)} ${point.y.toFixed(2)}`).join(" ");

export const areaPath = (points: ScaledPoint[], height: number, paddingY = 20) => {
  if (!points.length) {
    return "";
  }

  const first = points[0];
  const last = points[points.length - 1];
  return `${linePath(points)} L ${last.x.toFixed(2)} ${(height - paddingY).toFixed(2)} L ${first.x.toFixed(2)} ${(height - paddingY).toFixed(2)} Z`;
};
