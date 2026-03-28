import { Company, Sector } from "../types/dashboard";
import { buildScaledPoints, linePath } from "../utils/chart";
import { formatImpact, formatSignedPercent, toPercentLabel } from "../utils/format";
import Panel from "./Panel";

type CompanyDrilldownProps = {
  sector: Sector;
  selectedCompanyTicker: string;
  onSelectCompany: (ticker: string) => void;
};

const Sparkline = ({ company }: { company: Company }) => {
  const values = company.trend.slice(-8).map((point) => point.impact);
  const points = buildScaledPoints(values, 240, 80, 8, 10);

  return (
    <svg viewBox="0 0 240 80" className="sparkline" aria-hidden="true">
      <path d={linePath(points)} />
    </svg>
  );
};

const CompanyDrilldown = ({ sector, selectedCompanyTicker, onSelectCompany }: CompanyDrilldownProps) => (
  <Panel
    eyebrow="Company drilldown"
    title={`${sector.name} leaders`}
    subtitle="Company cards update with the selected sector and highlight signal strength, macro linkage, and near-term movement."
    className="company-panel"
  >
    <div className="company-grid">
      {sector.companies.map((company) => (
        <button
          key={company.ticker}
          type="button"
          className={`company-card ${company.ticker === selectedCompanyTicker ? "is-selected" : ""}`}
          onClick={() => onSelectCompany(company.ticker)}
        >
          <div className="company-card-top">
            <div>
              <span className="company-ticker">{company.ticker}</span>
              <h3>{company.name}</h3>
            </div>
            <span className="company-impact">{formatImpact(company.impactScore)}</span>
          </div>
          <p className="company-sentiment">{company.sentiment}</p>
          <Sparkline company={company} />
          <div className="company-metrics">
            <div>
              <span>1D</span>
              <strong>{formatSignedPercent(company.dailyMove)}</strong>
            </div>
            <div>
              <span>7D</span>
              <strong>{formatSignedPercent(company.weeklyMove)}</strong>
            </div>
            <div>
              <span>Corr</span>
              <strong>{toPercentLabel(company.correlation)}</strong>
            </div>
            <div>
              <span>Beta</span>
              <strong>{company.beta.toFixed(2)}</strong>
            </div>
          </div>
          <div className="company-footer">
            <span>{company.marketCap}</span>
            <span>{company.influence} influence</span>
          </div>
        </button>
      ))}
    </div>
  </Panel>
);

export default CompanyDrilldown;
