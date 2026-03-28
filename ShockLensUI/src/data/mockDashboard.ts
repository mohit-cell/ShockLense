import {
  Company,
  EventPulse,
  HeatmapItem,
  MacroIndicator,
  NetworkEdge,
  NetworkNode,
  Sector,
  StatusSignal,
  SummaryMetric,
  TimeRange,
  TrendPoint
} from "../types/dashboard";

const timeline = [
  { date: "2026-01-06", label: "Jan 06" },
  { date: "2026-01-13", label: "Jan 13" },
  { date: "2026-01-20", label: "Jan 20" },
  { date: "2026-01-27", label: "Jan 27" },
  { date: "2026-02-03", label: "Feb 03" },
  { date: "2026-02-10", label: "Feb 10" },
  { date: "2026-02-17", label: "Feb 17" },
  { date: "2026-02-24", label: "Feb 24" },
  { date: "2026-03-03", label: "Mar 03" },
  { date: "2026-03-10", label: "Mar 10" },
  { date: "2026-03-17", label: "Mar 17" },
  { date: "2026-03-24", label: "Mar 24" }
];

const buildSeries = (
  base: number,
  waveA: number,
  waveB: number,
  drift: number,
  benchmarkBase: number
): TrendPoint[] =>
  timeline.map((point, index) => {
    const primary =
      base +
      Math.sin(index * 0.78) * waveA +
      Math.cos(index * 0.43) * waveB +
      drift * index;
    const benchmark =
      benchmarkBase +
      Math.sin(index * 0.48) * (waveA * 0.52) +
      Math.cos(index * 0.31) * (waveB * 0.45) +
      drift * index * 0.55;

    return {
      date: point.date,
      label: point.label,
      impact: Number(primary.toFixed(2)),
      benchmark: Number(benchmark.toFixed(2)),
      pulse: Number((45 + Math.sin(index * 0.69) * 22 + index * 1.6).toFixed(2))
    };
  });

const energyCompanies: Company[] = [
  {
    ticker: "XOM",
    name: "Exxon Mobil",
    impactScore: 84,
    dailyMove: 2.7,
    weeklyMove: 6.8,
    correlation: 0.82,
    beta: 1.18,
    sentiment: "Oil supply sensitivity",
    marketCap: "$497B",
    influence: "High",
    trend: buildSeries(74, 9.6, 4.1, 0.6, 60)
  },
  {
    ticker: "CVX",
    name: "Chevron",
    impactScore: 78,
    dailyMove: 2.1,
    weeklyMove: 5.9,
    correlation: 0.78,
    beta: 1.06,
    sentiment: "Commodity-linked demand",
    marketCap: "$293B",
    influence: "High",
    trend: buildSeries(68, 8.3, 3.8, 0.54, 58)
  },
  {
    ticker: "SLB",
    name: "Schlumberger",
    impactScore: 73,
    dailyMove: 1.6,
    weeklyMove: 4.8,
    correlation: 0.76,
    beta: 1.24,
    sentiment: "Service-chain exposure",
    marketCap: "$73B",
    influence: "Medium",
    trend: buildSeries(62, 7.4, 3.1, 0.48, 54)
  }
];

const financialCompanies: Company[] = [
  {
    ticker: "JPM",
    name: "JPMorgan Chase",
    impactScore: 64,
    dailyMove: 1.1,
    weeklyMove: 3.2,
    correlation: 0.69,
    beta: 0.92,
    sentiment: "Rate repricing",
    marketCap: "$622B",
    influence: "High",
    trend: buildSeries(55, 6.8, 2.7, 0.36, 49)
  },
  {
    ticker: "GS",
    name: "Goldman Sachs",
    impactScore: 61,
    dailyMove: 0.8,
    weeklyMove: 2.5,
    correlation: 0.63,
    beta: 1.02,
    sentiment: "Liquidity volatility",
    marketCap: "$151B",
    influence: "Medium",
    trend: buildSeries(50, 6.1, 2.4, 0.34, 46)
  },
  {
    ticker: "BAC",
    name: "Bank of America",
    impactScore: 58,
    dailyMove: 0.6,
    weeklyMove: 1.9,
    correlation: 0.58,
    beta: 0.96,
    sentiment: "Consumer credit watch",
    marketCap: "$281B",
    influence: "Medium",
    trend: buildSeries(47, 5.4, 2.2, 0.28, 44)
  }
];

const healthcareCompanies: Company[] = [
  {
    ticker: "UNH",
    name: "UnitedHealth",
    impactScore: 42,
    dailyMove: 0.2,
    weeklyMove: 0.9,
    correlation: 0.42,
    beta: 0.72,
    sentiment: "Defensive rotation",
    marketCap: "$486B",
    influence: "Medium",
    trend: buildSeries(38, 3.9, 1.8, 0.16, 36)
  },
  {
    ticker: "JNJ",
    name: "Johnson & Johnson",
    impactScore: 36,
    dailyMove: -0.1,
    weeklyMove: 0.5,
    correlation: 0.35,
    beta: 0.64,
    sentiment: "Low shock sensitivity",
    marketCap: "$402B",
    influence: "Medium",
    trend: buildSeries(33, 3.4, 1.6, 0.12, 32)
  },
  {
    ticker: "PFE",
    name: "Pfizer",
    impactScore: 34,
    dailyMove: -0.2,
    weeklyMove: 0.1,
    correlation: 0.31,
    beta: 0.58,
    sentiment: "Muted macro linkage",
    marketCap: "$181B",
    influence: "Low",
    trend: buildSeries(31, 3.0, 1.5, 0.1, 30)
  }
];

const industrialCompanies: Company[] = [
  {
    ticker: "LMT",
    name: "Lockheed Martin",
    impactScore: 71,
    dailyMove: 1.9,
    weeklyMove: 4.6,
    correlation: 0.74,
    beta: 0.86,
    sentiment: "Defense budget acceleration",
    marketCap: "$123B",
    influence: "High",
    trend: buildSeries(63, 7.7, 3.1, 0.45, 51)
  },
  {
    ticker: "RTX",
    name: "RTX",
    impactScore: 67,
    dailyMove: 1.3,
    weeklyMove: 3.8,
    correlation: 0.68,
    beta: 0.91,
    sentiment: "Aerospace-defense rotation",
    marketCap: "$141B",
    influence: "Medium",
    trend: buildSeries(58, 6.9, 2.8, 0.41, 48)
  },
  {
    ticker: "CAT",
    name: "Caterpillar",
    impactScore: 54,
    dailyMove: 0.7,
    weeklyMove: 2.1,
    correlation: 0.52,
    beta: 1.01,
    sentiment: "Infrastructure resilience",
    marketCap: "$167B",
    influence: "Medium",
    trend: buildSeries(46, 5.6, 2.4, 0.24, 43)
  }
];

const technologyCompanies: Company[] = [
  {
    ticker: "AAPL",
    name: "Apple",
    impactScore: 57,
    dailyMove: 0.9,
    weeklyMove: 2.8,
    correlation: 0.61,
    beta: 1.04,
    sentiment: "Supply-chain read-through",
    marketCap: "$3.2T",
    influence: "High",
    trend: buildSeries(52, 6.2, 2.8, 0.32, 46)
  },
  {
    ticker: "MSFT",
    name: "Microsoft",
    impactScore: 49,
    dailyMove: 0.4,
    weeklyMove: 1.6,
    correlation: 0.53,
    beta: 0.93,
    sentiment: "Cloud demand insulation",
    marketCap: "$3.1T",
    influence: "High",
    trend: buildSeries(45, 5.1, 2.3, 0.22, 42)
  },
  {
    ticker: "NVDA",
    name: "NVIDIA",
    impactScore: 69,
    dailyMove: 1.8,
    weeklyMove: 5.1,
    correlation: 0.73,
    beta: 1.27,
    sentiment: "AI infrastructure sensitivity",
    marketCap: "$2.7T",
    influence: "High",
    trend: buildSeries(60, 8.8, 3.5, 0.44, 49)
  }
];

export const sectors: Sector[] = [
  {
    id: "energy",
    name: "Energy",
    etf: "XLE",
    impactScore: 82,
    dailyMove: 2.4,
    weeklyMove: 6.2,
    volatility: 74,
    momentum: 88,
    dominantMacro: "Oil",
    narrative: "Supply shocks and shipping disruptions are widening energy beta across producers and service firms.",
    companies: energyCompanies,
    trend: buildSeries(72, 9.2, 3.9, 0.58, 59)
  },
  {
    id: "financials",
    name: "Financials",
    etf: "XLF",
    impactScore: 61,
    dailyMove: 0.9,
    weeklyMove: 2.6,
    volatility: 56,
    momentum: 64,
    dominantMacro: "Fed Funds",
    narrative: "Rates and liquidity repricing are lifting stress across banks and capital markets desks.",
    companies: financialCompanies,
    trend: buildSeries(54, 6.2, 2.5, 0.34, 47)
  },
  {
    id: "healthcare",
    name: "Health Care",
    etf: "XLV",
    impactScore: 37,
    dailyMove: 0.1,
    weeklyMove: 0.6,
    volatility: 31,
    momentum: 42,
    dominantMacro: "CPI",
    narrative: "Defensive capital is rotating into health care as the market searches for stability.",
    companies: healthcareCompanies,
    trend: buildSeries(34, 3.6, 1.6, 0.12, 31)
  },
  {
    id: "industrials",
    name: "Industrials",
    etf: "XLI",
    impactScore: 66,
    dailyMove: 1.4,
    weeklyMove: 4.1,
    volatility: 63,
    momentum: 71,
    dominantMacro: "Defense Spend",
    narrative: "Defense primes and logistics-heavy names are pricing in a sharper geopolitical risk premium.",
    companies: industrialCompanies,
    trend: buildSeries(58, 7.1, 2.9, 0.4, 48)
  },
  {
    id: "technology",
    name: "Technology",
    etf: "XLK",
    impactScore: 58,
    dailyMove: 1.0,
    weeklyMove: 3.3,
    volatility: 61,
    momentum: 69,
    dominantMacro: "Semiconductor Demand",
    narrative: "Tech remains split between resilient platform demand and fragile global hardware supply chains.",
    companies: technologyCompanies,
    trend: buildSeries(51, 6.4, 2.7, 0.29, 44)
  }
];

export const macroIndicators: MacroIndicator[] = [
  {
    id: "oil",
    label: "Brent Oil",
    value: "$91.8",
    change: 2.6,
    tone: "Supply-led upside pressure",
    trend: buildSeries(66, 7.8, 3.4, 0.45, 53)
  },
  {
    id: "cpi",
    label: "CPI",
    value: "3.4%",
    change: 0.3,
    tone: "Sticky inflation backdrop",
    trend: buildSeries(34, 2.1, 1.0, 0.08, 31)
  },
  {
    id: "fed_rate",
    label: "Fed Funds",
    value: "5.25%",
    change: 0.0,
    tone: "Higher-for-longer regime",
    trend: buildSeries(49, 1.4, 0.8, 0.02, 47)
  },
  {
    id: "sp500",
    label: "S&P 500",
    value: "5,482",
    change: -0.6,
    tone: "Risk appetite fading",
    trend: buildSeries(44, 5.1, 2.0, 0.11, 41)
  }
];

export const events: EventPulse[] = [
  {
    date: "Mar 24",
    title: "Strategic shipping corridor disruption",
    type: "Logistics Shock",
    region: "Middle East",
    severity: 86,
    synopsis: "Freight volatility surged, lifting energy and industrial risk premia."
  },
  {
    date: "Mar 18",
    title: "New sanctions package announced",
    type: "Sanctions",
    region: "Eastern Europe",
    severity: 72,
    synopsis: "Cross-border finance and commodity routing adjusted within hours."
  },
  {
    date: "Mar 10",
    title: "Defense spending acceleration signal",
    type: "Policy",
    region: "North Atlantic",
    severity: 65,
    synopsis: "Defense-linked industrial names re-rated on procurement optimism."
  },
  {
    date: "Feb 28",
    title: "Critical infrastructure attack rumor",
    type: "Cyber",
    region: "Global",
    severity: 58,
    synopsis: "Technology hardware and cloud security names split sharply on sensitivity."
  }
];

export const statusSignals: StatusSignal[] = [
  {
    label: "Market Feed",
    value: "Updated 05 past the hour",
    detail: "Hourly snapshot cadence active"
  },
  {
    label: "Model Refresh",
    value: "18:00 ET",
    detail: "Daily retrain pipeline healthy"
  },
  {
    label: "Current Regime",
    value: "Shock-sensitive",
    detail: "Energy and defense lead sensitivity"
  }
];

export const summaryMetrics = (sectorUniverse: Sector[], selectedSector: Sector): SummaryMetric[] => {
  const totalCompanies = sectorUniverse.reduce((total, sector) => total + sector.companies.length, 0);
  const averageImpact = sectorUniverse.reduce((total, sector) => total + sector.impactScore, 0) / sectorUniverse.length;
  const strongest = [...sectorUniverse].sort((left, right) => right.impactScore - left.impactScore)[0];

  return [
    {
      label: "Sectors Tracked",
      value: String(sectors.length),
      changeLabel: "US equity sectors monitored",
      accent: "sky"
    },
    {
      label: "Companies Tracked",
      value: String(totalCompanies),
      changeLabel: "Cross-sector benchmark basket",
      accent: "violet"
    },
    {
      label: "Average Impact Score",
      value: `${averageImpact.toFixed(1)}`,
      changeLabel: "Current cross-market shock pressure",
      accent: "cyan"
    },
    {
      label: "Most Affected Sector",
      value: strongest.name,
      changeLabel: `${strongest.impactScore}/100 impact intensity`,
      accent: "amber"
    },
    {
      label: "Selected Focus",
      value: selectedSector.name,
      changeLabel: `${selectedSector.etf} • ${selectedSector.dominantMacro}`,
      accent: "rose"
    }
  ];
};

export const defaultSectorId = sectors[0].id;

export const timeRanges: TimeRange[] = ["7D", "30D", "90D"];

export const buildHeatmap = (selectedSectorId: string): { items: HeatmapItem[]; matrix: number[][] } => {
  const sector = sectors.find((entry) => entry.id === selectedSectorId) ?? sectors[0];
  const peerSectors = sectors.filter((entry) => entry.id !== sector.id);
  const items: HeatmapItem[] = [
    { id: sector.id, label: sector.name, type: "sector" },
    ...sector.companies.map((company) => ({
      id: company.ticker,
      label: company.ticker,
      type: "company" as const
    })),
    ...peerSectors.slice(0, 3).map((entry) => ({
      id: entry.id,
      label: entry.name,
      type: "sector" as const
    })),
    ...macroIndicators.slice(0, 3).map((indicator) => ({
      id: indicator.id,
      label: indicator.label,
      type: "macro" as const
    }))
  ];

  const size = items.length;
  const matrix = Array.from({ length: size }, (_, rowIndex) =>
    Array.from({ length: size }, (_, columnIndex) => {
      if (rowIndex === columnIndex) return 1;
      const left = Math.min(rowIndex, columnIndex);
      const right = Math.max(rowIndex, columnIndex);
      const distance = Math.abs(left - right);
      const base = 0.82 - distance * 0.09 + Math.sin((left + 1) * (right + 1)) * 0.12;
      return Number(Math.max(-0.84, Math.min(0.94, base)).toFixed(2));
    })
  );

  return { items, matrix };
};

export const buildNetwork = (selectedSectorId: string): { nodes: NetworkNode[]; edges: NetworkEdge[] } => {
  const sector = sectors.find((entry) => entry.id === selectedSectorId) ?? sectors[0];
  const peerSectors = sectors.filter((entry) => entry.id !== sector.id);

  const nodes: NetworkNode[] = [
    { id: sector.id, label: sector.name, type: "sector", x: 50, y: 16, strength: sector.impactScore },
    ...peerSectors.map((entry, index) => ({
      id: entry.id,
      label: entry.name,
      type: "sector" as const,
      x: 16 + index * 17,
      y: 40,
      strength: entry.impactScore
    })),
    ...sector.companies.map((company, index) => ({
      id: company.ticker,
      label: company.ticker,
      type: "company" as const,
      sector: sector.name,
      x: 22 + index * 28,
      y: 72,
      strength: company.impactScore
    })),
    ...macroIndicators.slice(0, 3).map((indicator, index) => ({
      id: indicator.id,
      label: indicator.label,
      type: "macro" as const,
      x: 20 + index * 30,
      y: 90,
      strength: 58 + index * 7
    }))
  ];

  const sectorEdges: NetworkEdge[] = peerSectors.map((entry) => ({
    source: sector.id,
    target: entry.id,
    weight: Number((0.4 + entry.impactScore / 200).toFixed(2)),
    sign: entry.impactScore > 50 ? "positive" : "negative"
  }));

  const companyEdges: NetworkEdge[] = sector.companies.map((company, index) => ({
    source: sector.id,
    target: company.ticker,
    weight: Number((0.62 + index * 0.08).toFixed(2)),
    sign: "positive"
  }));

  const macroEdges: NetworkEdge[] = sector.companies.flatMap((company, index) =>
    macroIndicators.slice(0, 3).map((indicator, macroIndex): NetworkEdge => ({
      source: company.ticker,
      target: indicator.id,
      weight: Number((0.34 + index * 0.05 + macroIndex * 0.07).toFixed(2)),
      sign: macroIndex === 1 ? "negative" : "positive"
    }))
  );

  const edges: NetworkEdge[] = [
    ...sectorEdges,
    ...companyEdges,
    ...macroEdges
  ];

  return { nodes, edges };
};
