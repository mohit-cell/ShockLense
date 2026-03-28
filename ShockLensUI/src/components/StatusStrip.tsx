import { StatusSignal } from "../types/dashboard";

type StatusStripProps = {
  signals: StatusSignal[];
};

const StatusStrip = ({ signals }: StatusStripProps) => (
  <div className="status-strip">
    {signals.map((signal) => (
      <article key={signal.label} className="status-card">
        <span>{signal.label}</span>
        <strong>{signal.value}</strong>
        <p>{signal.detail}</p>
      </article>
    ))}
  </div>
);

export default StatusStrip;
