import {
  buildHeatmap,
  buildNetwork,
  events as fallbackEvents,
  macroIndicators as fallbackMacroIndicators,
  sectors as fallbackSectors,
  statusSignals as fallbackStatusSignals
} from "../data/mockDashboard";
import {
  Company,
  EventPulse,
  HeatmapItem,
  MacroIndicator,
  NetworkEdge,
  NetworkNode,
  Sector,
  StatusSignal,
  TrendPoint,
  TrendMode
} from "../types/dashboard";
import {
  EventTimelineApiResponse,
  HeatmapApiResponse,
  MarketStatusApiResponse,
  ModelStatusApiResponse,
  NetworkApiResponse,
  SectorCompaniesApiResponse,
  SectorOverviewApiResponse,
  TrendApiResponse
} from "../types/api";
import { clamp } from "../utils/format";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://127.0.0.1:8000";

const sectorMetadataByName = new Map(fallbackSectors.map((sector) => [sector.name, sector]));
const companyMetadataByTicker = new Map(
  fallbackSectors.flatMap((sector) => sector.companies.map((company) => [company.ticker, company] as const))
);
const macroMetadataById = new Map(fallbackMacroIndicators.map((indicator) => [indicator.id, indicator]));

const fetchJson = async <T>(path: string): Promise<T> => {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) {
    throw new Error(`Request failed for ${path}: ${response.status}`);
  }
  return (await response.json()) as T;
};

const sectorId = (sectorName: string) => sectorName.toLowerCase().replace(/\s+/g, "-");

const safeWeeklyMove = (value: number | null | undefined, fallbackValue: number) => {
  if (value === null || value === undefined) {
    return fallbackValue;
  }
  return Math.abs(value) <= 1.5 ? value * 100 : value;
};

const formatTimestamp = (value: string | null | undefined) => {
  if (!value) {
    return "Unavailable";
  }
  return new Date(value).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  });
};

export const mapSectors = (payload: SectorOverviewApiResponse): Sector[] =>
  payload.sectors.map((row) => {
    const fallback = sectorMetadataByName.get(row.sector);
    return {
      id: sectorId(row.sector),
      name: row.sector,
      etf: row.sector_etf,
      impactScore: Math.round(row.predicted_impact_score),
      dailyMove: row.market_change_percent ?? fallback?.dailyMove ?? 0,
      weeklyMove: fallback?.weeklyMove ?? 0,
      volatility: fallback?.volatility ?? clamp(Math.round(row.predicted_impact_score * 0.82), 18, 96),
      momentum:
        fallback?.momentum ??
        clamp(Math.round(row.predicted_impact_score + (row.market_change_percent ?? 0) * 5 + 8), 20, 98),
      dominantMacro: fallback?.dominantMacro ?? "Macro composite",
      narrative:
        fallback?.narrative ??
        `${row.sector} is showing elevated sensitivity in the latest model refresh.`,
      companies: fallback?.companies ?? [],
      trend: fallback?.trend ?? [],
    };
  });

export const mapCompanies = (payload: SectorCompaniesApiResponse): Company[] =>
  payload.companies.map((row) => {
    const fallback = companyMetadataByTicker.get(row.ticker);
    const dominantCorrelation =
      row.corr_with_oil !== null && row.corr_with_oil !== undefined
        ? Math.abs(row.corr_with_oil)
        : Math.abs(row.corr_with_sp500 ?? fallback?.correlation ?? 0.42);

    return {
      ticker: row.ticker,
      name: row.company,
      impactScore: Math.round(row.predicted_impact_score),
      dailyMove: row.market_change_percent ?? fallback?.dailyMove ?? 0,
      weeklyMove: safeWeeklyMove(row.excess_return_vs_sector_7d, fallback?.weeklyMove ?? 0),
      correlation: dominantCorrelation,
      beta: row.beta_to_sp500 ?? row.beta_to_sector ?? fallback?.beta ?? 1,
      sentiment:
        fallback?.sentiment ??
        (row.corr_with_oil && Math.abs(row.corr_with_oil) > 0.6 ? "Oil-linked sensitivity" : "Market-linked response"),
      marketCap: fallback?.marketCap ?? "N/A",
      influence: fallback?.influence ?? (row.predicted_impact_score > 70 ? "High" : "Medium"),
      trend: fallback?.trend ?? []
    };
  });

export const mapHeatmap = (payload: HeatmapApiResponse): { items: HeatmapItem[]; matrix: number[][] } => ({
  items: payload.items.map((item) => ({
    id: item.id,
    label: item.label,
    type: item.item_type as "sector" | "company" | "macro"
  })),
  matrix: payload.matrix.map((row) => row.map((value) => value ?? 0))
});

export const mapNetwork = (payload: NetworkApiResponse): { nodes: NetworkNode[]; edges: NetworkEdge[] } => ({
  nodes: payload.nodes.map((node, index) => ({
    id: node.id,
    label: node.label,
    type: node.node_type as "sector" | "company" | "macro",
    sector: node.sector ?? undefined,
    x:
      node.node_type === "sector"
        ? 20 + (index % 5) * 16
        : node.node_type === "macro"
          ? 20 + (index % 3) * 30
          : 18 + (index % 6) * 13,
    y:
      node.node_type === "sector"
        ? 20 + Math.floor(index / 5) * 14
        : node.node_type === "macro"
          ? 84
          : 54 + Math.floor(index / 6) * 12,
    strength: node.score ?? 56
  })),
  edges: payload.edges.map((edge) => ({
    source: edge.source,
    target: edge.target,
    weight: edge.weight,
    sign: edge.sign === "negative" ? "negative" : "positive"
  }))
});

export const mapTrendSeries = (payload: TrendApiResponse): { title: string; benchmarkLabel: string; points: TrendPoint[] } => ({
  title: payload.source_label,
  benchmarkLabel: payload.benchmark_label,
  points: payload.points
});

export const mapEvents = (payload: EventTimelineApiResponse): EventPulse[] =>
  payload.events.map((event) => ({
    date: event.label,
    title: event.event_name,
    type: event.event_type,
    region: event.region ?? "Global",
    severity: Math.round(event.severity),
    synopsis: event.synopsis
  }));

export const mapStatusSignals = (
  sectors: Sector[],
  marketStatus?: MarketStatusApiResponse | null,
  modelStatus?: ModelStatusApiResponse | null,
  mode: "live" | "demo" = "live"
): StatusSignal[] => {
  const leader = [...sectors].sort((left, right) => right.impactScore - left.impactScore)[0];
  return [
    {
      label: "Data Source",
      value: mode === "live" ? "Backend live" : "Demo fallback",
      detail: mode === "live" ? "API-driven dashboard state" : "Static dataset for presentation continuity"
    },
    {
      label: "Market Feed",
      value: formatTimestamp(marketStatus?.latest_company_snapshot_time),
      detail: `${marketStatus?.company_snapshot_count ?? 0} tracked company snapshots in current cache`
    },
    {
      label: "Model Refresh",
      value: formatTimestamp(modelStatus?.latest_training_run?.finished_at ?? modelStatus?.generated_at),
      detail: modelStatus?.model_name ?? "Impact model"
    },
    {
      label: "Current Regime",
      value: leader ? `${leader.name} leads` : fallbackStatusSignals[2].value,
      detail: leader ? `${leader.impactScore}/100 predicted impact intensity` : fallbackStatusSignals[2].detail
    }
  ];
};

export const shockLensApi = {
  fetchSectorOverview: () => fetchJson<SectorOverviewApiResponse>("/api/sectors/overview"),
  fetchSectorCompanies: (sectorName: string) =>
    fetchJson<SectorCompaniesApiResponse>(`/api/sectors/${encodeURIComponent(sectorName)}/companies`),
  fetchHeatmap: (sectorName: string) =>
    fetchJson<HeatmapApiResponse>(`/api/correlations/heatmap?sector=${encodeURIComponent(sectorName)}&lookback_days=90`),
  fetchNetwork: (sectorName: string) =>
    fetchJson<NetworkApiResponse>(`/api/network?sector=${encodeURIComponent(sectorName)}&lookback_days=90&threshold=0.35`),
  fetchTrend: (mode: TrendMode, options: { sector?: string; ticker?: string; macroId?: string; lookbackDays?: number }) => {
    const params = new URLSearchParams({
      mode,
      lookback_days: String(options.lookbackDays ?? 90)
    });
    if (options.sector) params.set("sector", options.sector);
    if (options.ticker) params.set("ticker", options.ticker);
    if (options.macroId) params.set("macro_id", options.macroId);
    return fetchJson<TrendApiResponse>(`/api/trends/series?${params.toString()}`);
  },
  fetchEvents: (limit = 6) => fetchJson<EventTimelineApiResponse>(`/api/events/timeline?limit=${limit}`),
  fetchMarketStatus: () => fetchJson<MarketStatusApiResponse>("/api/market/status"),
  fetchModelStatus: () => fetchJson<ModelStatusApiResponse>("/api/model/status")
};

export const fallbackDataset = {
  sectors: fallbackSectors,
  events: fallbackEvents,
  macroIndicators: fallbackMacroIndicators,
  statusSignals: fallbackStatusSignals,
  heatmap: buildHeatmap(fallbackSectors[0].id),
  network: buildNetwork(fallbackSectors[0].id)
};
