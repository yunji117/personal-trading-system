import Link from "next/link";

import { RankingMarketCode, RealtimeRankingItem } from "../types";

type RealtimeRankingSectionProps = {
  market: RankingMarketCode;
  items: RealtimeRankingItem[];
  loading: boolean;
  error: string | null;
  updatedAt: string | null;
  onChangeMarket: (market: RankingMarketCode) => void;
  favoriteSymbols: Set<string>;
  onToggleFavoriteSymbol: (symbol: string, name?: string) => void;
};

const RANKING_MARKET_TABS: Array<{ code: RankingMarketCode; label: string }> = [
  { code: "KR", label: "한국" },
  { code: "US", label: "미국" },
  { code: "HK", label: "홍콩" },
];

function formatPrice(value: number, currency: RealtimeRankingItem["currency"]): string {
  if (currency === "KRW") {
    return `${Math.round(value).toLocaleString("ko-KR")}원`;
  }

  return `${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`;
}

function formatChangeRate(changeRate: number): string {
  const prefix = changeRate > 0 ? "+" : "";
  return `${prefix}${changeRate.toFixed(2)}%`;
}

function getChangeClassName(changeRate: number): string {
  if (changeRate > 0) {
    return "ranking-change ranking-change-up";
  }
  if (changeRate < 0) {
    return "ranking-change ranking-change-down";
  }
  return "ranking-change ranking-change-flat";
}

function formatUpdatedAt(value: string | null): string {
  if (!value) {
    return "-";
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "-";
  }

  return date.toLocaleTimeString("ko-KR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}

function buildTradeLink(symbol: string, market: RankingMarketCode, name: string): string {
  const params = new URLSearchParams({
    symbol,
    market,
    name,
  });
  return `/order/manual?${params.toString()}`;
}

export default function RealtimeRankingSection({
  market,
  items,
  loading,
  error,
  updatedAt,
  onChangeMarket,
  favoriteSymbols,
  onToggleFavoriteSymbol,
}: RealtimeRankingSectionProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2 className="panel-title">실시간 종목 순위</h2>
        <p className="ranking-meta">업데이트 {formatUpdatedAt(updatedAt)}</p>
      </div>

      <div className="ranking-tabs" role="tablist" aria-label="실시간 종목 순위 시장 탭">
        {RANKING_MARKET_TABS.map((tab) => (
          <button
            key={tab.code}
            type="button"
            role="tab"
            aria-selected={market === tab.code}
            className={market === tab.code ? "ranking-tab ranking-tab-active" : "ranking-tab"}
            onClick={() => onChangeMarket(tab.code)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? <p className="muted">실시간 순위를 불러오는 중입니다...</p> : null}
      {error ? <p className="error">{error}</p> : null}
      {!loading && !error && items.length === 0 ? <p className="muted">표시할 순위 데이터가 없습니다.</p> : null}

      {!loading && items.length > 0 ? (
        <div className="ranking-table-wrap">
          <table className="ranking-table">
            <thead>
              <tr>
                <th>순위</th>
                <th>종목</th>
                <th>현재가</th>
                <th>등락률</th>
                <th>거래량</th>
                <th>거래</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => {
                const normalizedSymbol = item.symbol.toUpperCase();
                const isFavorite = favoriteSymbols.has(normalizedSymbol);

                return (
                  <tr key={`${market}-${item.symbol}`}>
                    <td className="ranking-rank">{item.rank}</td>
                    <td>
                      <div className="stock-name-cell">
                        <button
                          type="button"
                          className={
                            isFavorite
                              ? "order-favorite-button order-symbol-star-button order-favorite-button-active"
                              : "order-favorite-button order-symbol-star-button"
                          }
                          aria-pressed={isFavorite}
                          aria-label={isFavorite ? `${item.symbol} 즐겨찾기 해제` : `${item.symbol} 즐겨찾기에 추가`}
                          onClick={() => onToggleFavoriteSymbol(item.symbol, item.name)}
                        >
                          {isFavorite ? "★" : "☆"}
                        </button>
                        <Link href={buildTradeLink(item.symbol, market, item.name)} className="ranking-name-link">
                          <p className="ranking-name">{item.name}</p>
                          <p className="ranking-symbol">{item.symbol}</p>
                        </Link>
                      </div>
                    </td>
                    <td>{formatPrice(item.price, item.currency)}</td>
                    <td>
                      <span className={getChangeClassName(item.change_rate)}>
                        {formatChangeRate(item.change_rate)}
                      </span>
                    </td>
                    <td>{item.volume.toLocaleString("ko-KR")}</td>
                    <td>
                      <Link href={buildTradeLink(item.symbol, market, item.name)} className="ranking-trade-link">
                        매매
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}
