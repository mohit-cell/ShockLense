import { MacroIndicator, Sector, TimeRange, TrendMode } from "../types/dashboard";

type FiltersBarProps = {
  sectors: Sector[];
  selectedSectorId: string;
  selectedCompanyTicker: string;
  selectedRange: TimeRange;
  trendMode: TrendMode;
  selectedMacroId: string;
  macroIndicators: MacroIndicator[];
  onSectorChange: (sectorId: string) => void;
  onCompanyChange: (ticker: string) => void;
  onRangeChange: (range: TimeRange) => void;
  onTrendModeChange: (mode: TrendMode) => void;
  onMacroChange: (macroId: string) => void;
};

const FiltersBar = ({
  sectors,
  selectedSectorId,
  selectedCompanyTicker,
  selectedRange,
  trendMode,
  selectedMacroId,
  macroIndicators,
  onSectorChange,
  onCompanyChange,
  onRangeChange,
  onTrendModeChange,
  onMacroChange
}: FiltersBarProps) => {
  const selectedSector = sectors.find((sector) => sector.id === selectedSectorId) ?? sectors[0];

  return (
    <section className="filters-bar">
      <div className="filter-block">
        <span className="filter-label">Sector Focus</span>
        <div className="pill-row">
          {sectors.map((sector) => (
            <button
              key={sector.id}
              className={`filter-pill ${sector.id === selectedSectorId ? "is-active" : ""}`}
              onClick={() => onSectorChange(sector.id)}
              type="button"
            >
              {sector.name}
            </button>
          ))}
        </div>
      </div>

      <div className="filter-block">
        <span className="filter-label">Trend Scope</span>
        <div className="pill-row">
          {(["sector", "company", "macro"] as TrendMode[]).map((mode) => (
            <button
              key={mode}
              className={`filter-pill ${mode === trendMode ? "is-active" : ""}`}
              onClick={() => onTrendModeChange(mode)}
              type="button"
            >
              {mode}
            </button>
          ))}
        </div>
      </div>

      <div className="filter-grid">
        <label className="select-field">
          <span>Company</span>
          <select value={selectedCompanyTicker} onChange={(event) => onCompanyChange(event.target.value)}>
            {selectedSector.companies.map((company) => (
              <option key={company.ticker} value={company.ticker}>
                {company.name} ({company.ticker})
              </option>
            ))}
          </select>
        </label>

        <label className="select-field">
          <span>Macro Lens</span>
          <select value={selectedMacroId} onChange={(event) => onMacroChange(event.target.value)}>
            {macroIndicators.map((indicator) => (
              <option key={indicator.id} value={indicator.id}>
                {indicator.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="filter-block">
        <span className="filter-label">Time Range</span>
        <div className="pill-row">
          {(["7D", "30D", "90D"] as TimeRange[]).map((range) => (
            <button
              key={range}
              className={`filter-pill ${range === selectedRange ? "is-active" : ""}`}
              onClick={() => onRangeChange(range)}
              type="button"
            >
              {range}
            </button>
          ))}
        </div>
      </div>
    </section>
  );
};

export default FiltersBar;
