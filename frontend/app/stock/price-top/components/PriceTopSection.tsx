import Link from "next/link";

import { PriceSortOrder, PriceTopItem, RankingMarketCode } from "../../ranking/types";

type PriceTopSectionProps = {
  market: RankingMarketCode;
  sort: PriceSortOrder;
  items: PriceTopItem[];
  loading: boolean;
  error: string | null;
  updatedAt: string | null;
  onChangeMarket: (market: RankingMarketCode) => void;
  onChangeSort: (sort: PriceSortOrder) => void;
  favoriteSymbols: Set<string>;
  onToggleFavoriteSymbol: (symbol: string, name?: string) => void;
};

const MARKET_TABS: Array<{ code: RankingMarketCode; label: string }> = [
  { code: "KR", label: "한국" },
  { code: "US", label: "미국" },
  { code: "HK", label: "홍콩" },
];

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

function formatPrice(value: number, currency: PriceTopItem["currency"]): string {
  if (currency === "KRW") {
    return `${Math.round(value).toLocaleString("ko-KR")}원`;
  }

  return `${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`;
}

function buildTradeLink(symbol: string, market: RankingMarketCode, name: string): string {
  const params = new URLSearchParams({
    symbol,
    market,
    name,
  });
  return `/order/manual?${params.toString()}`;
}

export default function PriceTopSection({
  market,
  sort,
  items,
  loading,
  error,
  updatedAt,
  onChangeMarket,
  onChangeSort,
  favoriteSymbols,
  onToggleFavoriteSymbol,
}: PriceTopSectionProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2 className="panel-title">가격 Top 10 (연동 종목 기준)</h2>
        <p className="ranking-meta">업데이트 {formatUpdatedAt(updatedAt)}</p>
      </div>

      <div className="ranking-controls">
        <div className="ranking-tabs" role="tablist" aria-label="전체 종목 가격 Top 10 시장 탭">
          {MARKET_TABS.map((tab) => (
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

        <div className="ranking-sort-buttons" aria-label="전체 종목 가격 정렬">
          <button
            type="button"
            className={sort === "LOW" ? "ranking-sort-button ranking-sort-button-active" : "ranking-sort-button"}
            onClick={() => onChangeSort("LOW")}
          >
            가격 낮은 순
          </button>
          <button
            type="button"
            className={sort === "HIGH" ? "ranking-sort-button ranking-sort-button-active" : "ranking-sort-button"}
            onClick={() => onChangeSort("HIGH")}
          >
            가격 높은 순
          </button>
        </div>
      </div>

      {loading ? <p className="muted">Top 10 데이터를 불러오는 중입니다...</p> : null}
      {error ? <p className="error">{error}</p> : null}
      {!loading && !error && items.length === 0 ? <p className="muted">표시할 가격 데이터가 없습니다.</p> : null}

      {!loading && items.length > 0 ? (
        <div className="ranking-table-wrap">
          <table className="ranking-table ranking-table-price-top">
            <thead>
              <tr>
                <th>순위</th>
                <th>종목</th>
                <th>현재가</th>
                <th>거래</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => {
                const normalizedSymbol = item.symbol.toUpperCase();
                const isFavorite = favoriteSymbols.has(normalizedSymbol);

                return (
                  <tr key={`${market}-${sort}-${item.symbol}`}>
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
