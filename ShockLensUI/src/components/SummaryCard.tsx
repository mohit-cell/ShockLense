import { SummaryMetric } from "../types/dashboard";

type SummaryCardProps = {
  metric: SummaryMetric;
};

const SummaryCard = ({ metric }: SummaryCardProps) => (
  <article className={`summary-card summary-card-${metric.accent}`}>
    <span className="summary-label">{metric.label}</span>
    <strong>{metric.value}</strong>
    <p>{metric.changeLabel}</p>
  </article>
);

export default SummaryCard;
