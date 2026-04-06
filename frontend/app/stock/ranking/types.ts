export type RankingMarketCode = "KR" | "US" | "HK";
export type RankingCurrencyCode = "KRW" | "USD" | "HKD";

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
