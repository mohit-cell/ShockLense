import { useEffect, useState } from "react";
import {
  buildHeatmap,
  buildNetwork,
  events as fallbackEvents,
  macroIndicators as fallbackMacroIndicators,
  sectors as fallbackSectors
} from "../data/mockDashboard";
import { EventPulse, MacroIndicator, Sector, StatusSignal, TimeRange, TrendMode, TrendPoint } from "../types/dashboard";
import {
  fallbackDataset,
  mapCompanies,
  mapEvents,
  mapHeatmap,
  mapNetwork,
  mapSectors,
  mapStatusSignals,
  mapTrendSeries,
  shockLensApi
} from "../services/shockLensApi";

type TrendPayload = {
  title: string;
  benchmarkLabel: string;
  points: TrendPoint[];
};

type UseShockLensDashboardArgs = {
  selectedSectorId: string;
  selectedCompanyTicker: string;
  selectedRange: TimeRange;
  trendMode: TrendMode;
  selectedMacroId: string;
};

type UseShockLensDashboardResult = {
  sectors: Sector[];
  macroIndicators: MacroIndicator[];
  events: EventPulse[];
  statusSignals: StatusSignal[];
  heatmap: { items: ReturnType<typeof buildHeatmap>["items"]; matrix: number[][] };
  network: { nodes: ReturnType<typeof buildNetwork>["nodes"]; edges: ReturnType<typeof buildNetwork>["edges"] };
  trend: TrendPayload;
  sourceMode: "live" | "demo";
  notice: string | null;
};

const fallbackTrendFor = (
  mode: TrendMode,
  selectedSectorId: string,
  selectedCompanyTicker: string,
  selectedMacroId: string
): TrendPayload => {
  const fallbackSector = fallbackSectors.find((sector) => sector.id === selectedSectorId) ?? fallbackSectors[0];
  const fallbackCompany =
    fallbackSector.companies.find((company) => company.ticker === selectedCompanyTicker) ?? fallbackSector.companies[0];
  const fallbackMacro =
    fallbackMacroIndicators.find((indicator) => indicator.id === selectedMacroId) ?? fallbackMacroIndicators[0];

  if (mode === "company") {
    return {
      title: `${fallbackCompany.name} (${fallbackCompany.ticker})`,
      benchmarkLabel: `${fallbackSector.name} sector`,
      points: fallbackCompany.trend
    };
  }
  if (mode === "macro") {
    return {
      title: fallbackMacro.label,
      benchmarkLabel: fallbackMacro.id === "sp500" ? "S&P 500 5-day mean" : "S&P 500 backdrop",
      points: fallbackMacro.trend
    };
  }
  return {
    title: fallbackSector.name,
    benchmarkLabel: "All sectors average",
    points: fallbackSector.trend
  };
};

export const useShockLensDashboard = ({
  selectedSectorId,
  selectedCompanyTicker,
  selectedRange,
  trendMode,
  selectedMacroId
}: UseShockLensDashboardArgs): UseShockLensDashboardResult => {
  const [sectors, setSectors] = useState<Sector[]>(fallbackDataset.sectors);
  const [events, setEvents] = useState<EventPulse[]>(fallbackDataset.events);
  const [statusSignals, setStatusSignals] = useState<StatusSignal[]>(fallbackDataset.statusSignals);
  const [heatmap, setHeatmap] = useState(fallbackDataset.heatmap);
  const [network, setNetwork] = useState(fallbackDataset.network);
  const [trend, setTrend] = useState<TrendPayload>(
    fallbackTrendFor("sector", fallbackSectors[0].id, fallbackSectors[0].companies[0].ticker, fallbackMacroIndicators[0].id)
  );
  const [sourceMode, setSourceMode] = useState<"live" | "demo">("demo");
  const [notice, setNotice] = useState<string | null>("Connecting to backend...");
  const selectedSectorName = (sectors.find((sector) => sector.id === selectedSectorId) ?? sectors[0])?.name;

  useEffect(() => {
    let cancelled = false;

    const loadInitial = async () => {
      try {
        const [overview, marketStatus, modelStatus, timeline] = await Promise.all([
          shockLensApi.fetchSectorOverview(),
          shockLensApi.fetchMarketStatus(),
          shockLensApi.fetchModelStatus(),
          shockLensApi.fetchEvents(6)
        ]);
        if (cancelled) {
          return;
        }

        const nextSectors = mapSectors(overview);
        setSectors(nextSectors);
        setEvents(timeline.events.length ? mapEvents(timeline) : fallbackEvents);
        setStatusSignals(mapStatusSignals(nextSectors, marketStatus, modelStatus, "live"));
        setSourceMode("live");
        setNotice(null);
      } catch {
        if (cancelled) {
          return;
        }
        setSectors(fallbackDataset.sectors);
        setEvents(fallbackDataset.events);
        setStatusSignals(mapStatusSignals(fallbackDataset.sectors, null, null, "demo"));
        setSourceMode("demo");
        setNotice("Backend unavailable. Using the built-in demo dataset.");
      }
    };

    loadInitial();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    const selectedSector = sectors.find((sector) => sector.id === selectedSectorId) ?? sectors[0];
    if (!selectedSector) {
      return;
    }

    const loadSectorDetail = async () => {
      try {
        const [companiesPayload, heatmapPayload, networkPayload] = await Promise.all([
          shockLensApi.fetchSectorCompanies(selectedSector.name),
          shockLensApi.fetchHeatmap(selectedSector.name),
          shockLensApi.fetchNetwork(selectedSector.name)
        ]);
        if (cancelled) {
          return;
        }

        const companies = mapCompanies(companiesPayload);
        setSectors((current) =>
          current.map((sector) =>
            sector.id === selectedSectorId
              ? {
                  ...sector,
                  companies
                }
              : sector
          )
        );
        setHeatmap(mapHeatmap(heatmapPayload));
        setNetwork(mapNetwork(networkPayload));
        if (sourceMode === "demo") {
          setNotice("Using demo data for the dashboard until the backend responds.");
        } else {
          setNotice(null);
        }
      } catch {
        if (cancelled) {
          return;
        }
        const fallbackSector = fallbackSectors.find((sector) => sector.id === selectedSectorId) ?? fallbackSectors[0];
        setSectors((current) =>
          current.map((sector) =>
            sector.id === fallbackSector.id
              ? {
                  ...sector,
                  companies: fallbackSector.companies,
                  trend: fallbackSector.trend
                }
              : sector
          )
        );
        setHeatmap(buildHeatmap(fallbackSector.id));
        setNetwork(buildNetwork(fallbackSector.id));
        if (sourceMode === "live") {
          setNotice("Some detail panels are using fallback demo data.");
        }
      }
    };

    loadSectorDetail();
    return () => {
      cancelled = true;
    };
  }, [selectedSectorId, selectedSectorName, sourceMode]);

  useEffect(() => {
    let cancelled = false;
    const selectedSector = sectors.find((sector) => sector.id === selectedSectorId) ?? sectors[0];
    const lookbackDays = selectedRange === "7D" ? 7 : selectedRange === "30D" ? 30 : 90;

    if (!selectedSector) {
      return;
    }

    const loadTrend = async () => {
      try {
        const payload = await shockLensApi.fetchTrend(trendMode, {
          sector: selectedSector.name,
          ticker: trendMode === "company" ? selectedCompanyTicker : undefined,
          macroId: trendMode === "macro" ? selectedMacroId : undefined,
          lookbackDays
        });

        if (cancelled) {
          return;
        }

        setTrend(mapTrendSeries(payload));
      } catch {
        if (cancelled) {
          return;
        }
        setTrend(fallbackTrendFor(trendMode, selectedSectorId, selectedCompanyTicker, selectedMacroId));
      }
    };

    loadTrend();
    return () => {
      cancelled = true;
    };
  }, [selectedCompanyTicker, selectedMacroId, selectedRange, selectedSectorId, selectedSectorName, trendMode]);

  return {
    sectors,
    macroIndicators: fallbackMacroIndicators,
    events,
    statusSignals,
    heatmap,
    network,
    trend,
    sourceMode,
    notice
  };
};
