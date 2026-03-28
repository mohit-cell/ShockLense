import { Sector, SummaryMetric } from "../types/dashboard";
import SummaryCard from "./SummaryCard";

type HeroBannerProps = {
  selectedSector: Sector;
  metrics: SummaryMetric[];
};

const HeroBanner = ({ selectedSector, metrics }: HeroBannerProps) => {
  const haloStyle = {
    background: `conic-gradient(from 220deg, rgba(94, 235, 255, 0.92) 0%, rgba(123, 92, 255, 0.82) ${selectedSector.impactScore}%, rgba(255, 255, 255, 0.08) ${selectedSector.impactScore}% 100%)`
  };

  return (
    <section className="hero-banner">
      <div className="hero-copy">
        <div className="eyebrow-pill">Shock response intelligence</div>
        <h1>ShockLens</h1>
        <p className="hero-tagline">
          Trace how global events ripple through sectors, companies, and macro signals with an
          immersive market-impact dashboard built for live demos and fast insight.
        </p>
        <div className="hero-meta">
          <div>
            <span className="hero-meta-label">Active focus</span>
            <strong>{selectedSector.name}</strong>
          </div>
          <div>
            <span className="hero-meta-label">Dominant driver</span>
            <strong>{selectedSector.dominantMacro}</strong>
          </div>
          <div>
            <span className="hero-meta-label">Narrative</span>
            <strong>{selectedSector.narrative}</strong>
          </div>
        </div>
      </div>

      <div className="hero-orbit">
        <div className="hero-orbit-ring" style={haloStyle}>
          <div className="hero-orbit-core">
            <span>Impact Score</span>
            <strong>{selectedSector.impactScore}</strong>
            <p>{selectedSector.etf}</p>
          </div>
        </div>
        <div className="hero-orbit-caption">
          <div>
            <span>Weekly move</span>
            <strong>{selectedSector.weeklyMove >= 0 ? "+" : ""}{selectedSector.weeklyMove.toFixed(1)}%</strong>
          </div>
          <div>
            <span>Volatility pulse</span>
            <strong>{selectedSector.volatility}/100</strong>
          </div>
        </div>
      </div>

      <div className="summary-grid">
        {metrics.map((metric) => (
          <SummaryCard key={metric.label} metric={metric} />
        ))}
      </div>
    </section>
  );
};

export default HeroBanner;
