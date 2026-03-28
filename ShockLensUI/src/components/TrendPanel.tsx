import { EventPulse, TimeRange, TrendMode, TrendPoint } from "../types/dashboard";
import { areaPath, buildScaledPoints, linePath } from "../utils/chart";
import { formatImpact, formatSignedPercent, rangeWindow } from "../utils/format";
import Panel from "./Panel";

type TrendPanelProps = {
  mode: TrendMode;
  range: TimeRange;
  title: string;
  benchmarkLabel: string;
  points: TrendPoint[];
  events: EventPulse[];
};

const monthOrder = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const parseLabel = (label: string) => {
  const [month, day] = label.split(" ");
  return { month, day: Number(day) };
};

const nearestEventPoint = (event: EventPulse, points: TrendPoint[]) => {
  const target = parseLabel(event.date);
  let bestIndex = 0;
  let bestDistance = Number.POSITIVE_INFINITY;

  points.forEach((point, index) => {
    const candidate = parseLabel(point.label);
    const monthDistance = Math.abs(monthOrder.indexOf(candidate.month) - monthOrder.indexOf(target.month));
    const distance = monthDistance * 31 + Math.abs(candidate.day - target.day);
    if (distance < bestDistance) {
      bestDistance = distance;
      bestIndex = index;
    }
  });

  return bestIndex;
};

const TrendPanel = ({ mode, range, title, benchmarkLabel, points: sourcePoints, events }: TrendPanelProps) => {
  const points = sourcePoints.slice(-rangeWindow(range));
  const impactPoints = buildScaledPoints(points.map((point) => point.impact), 880, 360);
  const benchmarkPoints = buildScaledPoints(points.map((point) => point.benchmark), 880, 360);
  const current = points[points.length - 1] ?? { impact: 0, benchmark: 0, pulse: 0, date: "", label: "" };
  const delta = current.impact - current.benchmark;

  return (
    <Panel
      eyebrow="Trend"
      title={title}
      subtitle={`Time-series view of changing impact, ${benchmarkLabel.toLowerCase()}, and event pressure.`}
      className="trend-panel"
      action={<span className="trend-range-tag">{range}</span>}
    >
      <div className="trend-stats">
        <div>
          <span>Current impact</span>
          <strong>{formatImpact(current.impact)}</strong>
        </div>
        <div>
          <span>Relative to baseline</span>
          <strong>{formatSignedPercent(delta / 8)}</strong>
        </div>
        <div>
          <span>Signal pulse</span>
          <strong>{Math.round(current.pulse)}/100</strong>
        </div>
      </div>

      <div className="trend-chart-shell">
        <svg viewBox="0 0 880 360" className="trend-chart" role="img" aria-label="Impact trend over time">
          <defs>
            <linearGradient id="trendArea" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="rgba(88, 221, 255, 0.42)" />
              <stop offset="100%" stopColor="rgba(88, 221, 255, 0.02)" />
            </linearGradient>
          </defs>

          {[0, 1, 2, 3].map((gridLine) => (
            <line
              key={gridLine}
              x1="24"
              y1={40 + gridLine * 72}
              x2="856"
              y2={40 + gridLine * 72}
              className="trend-gridline"
            />
          ))}

          <path d={areaPath(impactPoints, 360)} fill="url(#trendArea)" />
          <path d={linePath(benchmarkPoints)} className="trend-benchmark" />
          <path d={linePath(impactPoints)} className="trend-primary" />

          {impactPoints.map((point, index) => (
            <g key={points[index].date}>
              <circle cx={point.x} cy={point.y} r="4.5" className="trend-marker" />
              <text x={point.x} y="338" textAnchor="middle" className="trend-axis-label">
                {points[index].label}
              </text>
            </g>
          ))}

          {events.slice(0, 3).map((event) => {
            const index = nearestEventPoint(event, points);
            const marker = impactPoints[index];
            return (
              <g key={event.title}>
                <line x1={marker.x} y1="32" x2={marker.x} y2="310" className="event-marker-line" />
                <circle cx={marker.x} cy="28" r="5" className="event-marker-dot" />
              </g>
            );
          })}
        </svg>
      </div>
    </Panel>
  );
};

export default TrendPanel;
