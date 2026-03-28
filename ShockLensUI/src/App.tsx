import { useEffect, useState } from "react";
import CompanyDrilldown from "./components/CompanyDrilldown";
import CorrelationHeatmap from "./components/CorrelationHeatmap";
import EventPulse from "./components/EventPulse";
import FiltersBar from "./components/FiltersBar";
import HeroBanner from "./components/HeroBanner";
import NetworkView from "./components/NetworkView";
import SectorImpactPanel from "./components/SectorImpactPanel";
import StatusStrip from "./components/StatusStrip";
import TrendPanel from "./components/TrendPanel";
import { useShockLensDashboard } from "./hooks/useShockLensDashboard";
import {
  defaultSectorId,
  summaryMetrics
} from "./data/mockDashboard";
import { TimeRange, TrendMode } from "./types/dashboard";

const App = () => {
  const [selectedSectorId, setSelectedSectorId] = useState(defaultSectorId);
  const [selectedCompanyTicker, setSelectedCompanyTicker] = useState("XOM");
  const [selectedRange, setSelectedRange] = useState<TimeRange>("30D");
  const [trendMode, setTrendMode] = useState<TrendMode>("sector");
  const [selectedMacroId, setSelectedMacroId] = useState("oil");

  const {
    sectors,
    macroIndicators,
    events,
    statusSignals,
    heatmap,
    network,
    trend
  } = useShockLensDashboard({
    selectedSectorId,
    selectedCompanyTicker,
    selectedRange,
    trendMode,
    selectedMacroId
  });

  const selectedSector = sectors.find((sector) => sector.id === selectedSectorId) ?? sectors[0];
  const selectedCompany =
    selectedSector.companies.find((company) => company.ticker === selectedCompanyTicker) ?? selectedSector.companies[0];

  useEffect(() => {
    if (!selectedSector) {
      return;
    }
    const companyExists = selectedSector.companies.some((company) => company.ticker === selectedCompanyTicker);
    if (!companyExists && selectedSector.companies[0]) {
      setSelectedCompanyTicker(selectedSector.companies[0].ticker);
    }
  }, [selectedCompanyTicker, selectedSector]);

  const handleSectorChange = (sectorId: string) => {
    const nextSector = sectors.find((sector) => sector.id === sectorId) ?? sectors[0];
    setSelectedSectorId(nextSector.id);
    if (nextSector.companies[0]) {
      setSelectedCompanyTicker(nextSector.companies[0].ticker);
    }
  };

  return (
    <div className="app-shell">
      <div className="space-layer space-layer-one" />
      <div className="space-layer space-layer-two" />
      <main className="dashboard-shell">
        <HeroBanner selectedSector={selectedSector} metrics={summaryMetrics(sectors, selectedSector)} />
        <StatusStrip signals={statusSignals} />

        <FiltersBar
          sectors={sectors}
          selectedSectorId={selectedSectorId}
          selectedCompanyTicker={selectedCompany.ticker}
          selectedRange={selectedRange}
          trendMode={trendMode}
          selectedMacroId={selectedMacroId}
          macroIndicators={macroIndicators}
          onSectorChange={handleSectorChange}
          onCompanyChange={setSelectedCompanyTicker}
          onRangeChange={setSelectedRange}
          onTrendModeChange={setTrendMode}
          onMacroChange={setSelectedMacroId}
        />

        <section className="dashboard-two-column">
          <SectorImpactPanel
            sectors={sectors}
            selectedSectorId={selectedSectorId}
            onSelectSector={handleSectorChange}
          />
          <CompanyDrilldown
            sector={selectedSector}
            selectedCompanyTicker={selectedCompany.ticker}
            onSelectCompany={setSelectedCompanyTicker}
          />
        </section>

        <section className="dashboard-visual-grid">
          <CorrelationHeatmap
            selectedSector={selectedSector}
            items={heatmap.items}
            matrix={heatmap.matrix}
          />
          <NetworkView
            selectedSector={selectedSector}
            nodes={network.nodes}
            edges={network.edges}
          />
        </section>

        <section className="dashboard-bottom-grid">
          <TrendPanel
            mode={trendMode}
            range={selectedRange}
            title={trend.title}
            benchmarkLabel={trend.benchmarkLabel}
            points={trend.points}
            events={events}
          />
          <EventPulse events={events} />
        </section>
      </main>
    </div>
  );
};

export default App;
