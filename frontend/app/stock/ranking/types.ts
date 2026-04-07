export type RankingMarketCode = "KR" | "US" | "HK";
export type RankingCurrencyCode = "KRW" | "USD" | "HKD";
export type PriceSortOrder = "LOW" | "HIGH";

export type RealtimeRankingItem = {
  rank: number;
  symbol: string;
  name: string;
  price: number;
  change_rate: number;
  volume: number;
  turnover: number;
  currency: RankingCurrencyCode;
};

export type RealtimeStockRankingResponse = {
  market: RankingMarketCode;
  updated_at: string;
  items: RealtimeRankingItem[];
};

export type PriceTopItem = {
  rank: number;
  symbol: string;
  name: string;
  price: number;
  currency: RankingCurrencyCode;
};

export type PriceTopResponse = {
  market: RankingMarketCode;
  sort: PriceSortOrder;
  updated_at: string;
  items: PriceTopItem[];
};

export type StockUniverseItem = {
  symbol: string;
  name: string;
};

export type StockUniverseResponse = {
  market: RankingMarketCode;
  query: string;
  page: number;
  page_size: number;
  total: number;
  items: StockUniverseItem[];
};
