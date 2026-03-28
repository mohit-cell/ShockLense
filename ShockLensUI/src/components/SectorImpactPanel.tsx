import { Sector } from "../types/dashboard";
import { formatImpact, formatSignedPercent } from "../utils/format";
import Panel from "./Panel";

type SectorImpactPanelProps = {
  sectors: Sector[];
  selectedSectorId: string;
  onSelectSector: (sectorId: string) => void;
};

const SectorImpactPanel = ({ sectors, selectedSectorId, onSelectSector }: SectorImpactPanelProps) => {
  const ranked = [...sectors].sort((left, right) => right.impactScore - left.impactScore);
  const selectedSector = sectors.find((sector) => sector.id === selectedSectorId) ?? ranked[0];

  return (
    <Panel
      eyebrow="Sector impact"
      title="Cross-sector pressure map"
      subtitle="Five sectors ranked by predicted shock intensity, momentum, and current macro regime."
      className="sector-panel"
    >
      <div className="sector-layout">
        <div className="sector-rankings">
          {ranked.map((sector, index) => (
            <button
              key={sector.id}
              type="button"
              className={`sector-card ${sector.id === selectedSectorId ? "is-selected" : ""}`}
              onClick={() => onSelectSector(sector.id)}
            >
              <div className="sector-card-head">
                <span className="sector-rank">#{index + 1}</span>
                <span className="sector-ticker">{sector.etf}</span>
              </div>
              <div className="sector-card-main">
                <h3>{sector.name}</h3>
                <strong>{formatImpact(sector.impactScore)}</strong>
              </div>
              <div className="sector-bar-track">
                <div className="sector-bar-fill" style={{ width: `${sector.impactScore}%` }} />
              </div>
              <div className="sector-card-meta">
                <span>{formatSignedPercent(sector.dailyMove)} today</span>
                <span>{sector.dominantMacro}</span>
              </div>
            </button>
          ))}
        </div>

        <article className="sector-focus-card">
          <div className="sector-focus-header">
            <span className="eyebrow-pill small">Selected sector</span>
            <h3>{selectedSector.name}</h3>
          </div>
          <p>{selectedSector.narrative}</p>
          <div className="focus-stat-grid">
            <div>
              <span>Impact</span>
              <strong>{selectedSector.impactScore}</strong>
            </div>
            <div>
              <span>Momentum</span>
              <strong>{selectedSector.momentum}</strong>
            </div>
            <div>
              <span>Volatility</span>
              <strong>{selectedSector.volatility}</strong>
            </div>
            <div>
              <span>Companies</span>
              <strong>{selectedSector.companies.length}</strong>
            </div>
          </div>
          <div className="focus-tags">
            <span>{selectedSector.etf}</span>
            <span>{selectedSector.dominantMacro}</span>
            <span>{formatSignedPercent(selectedSector.weeklyMove)} weekly</span>
          </div>
        </article>
      </div>
    </Panel>
  );
};

export default SectorImpactPanel;
