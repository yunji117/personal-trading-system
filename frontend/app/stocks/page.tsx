"use client";

import Link from "next/link";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";

import DashboardShell from "../components/DashboardShell";
import { useFavoriteSymbols } from "../hooks/useFavoriteSymbols";
import { RankingMarketCode, StockUniverseResponse, UniverseSortOrder } from "../stock/ranking/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const DEFAULT_PAGE_SIZE = 30;

const MARKET_TABS: Array<{ code: RankingMarketCode; label: string }> = [
  { code: "KR", label: "한국" },
  { code: "US", label: "미국" },
  { code: "HK", label: "홍콩" },
];

function normalizeMarketCode(value: string | null): RankingMarketCode | null {
  if (!value) {
    return null;
  }

  const normalized = value.trim().toUpperCase();
  if (normalized === "KR" || normalized === "US" || normalized === "HK") {
    return normalized;
  }

  return null;
}

function parseErrorMessage(data: unknown, fallback: string): string {
  if (typeof data === "object" && data !== null) {
    if ("detail" in data && typeof (data as { detail?: unknown }).detail === "string") {
      return (data as { detail: string }).detail;
    }
    if ("message" in data && typeof (data as { message?: unknown }).message === "string") {
      return (data as { message: string }).message;
    }
  }
  return fallback;
}

async function fetchUniverse(
  market: RankingMarketCode,
  sort: UniverseSortOrder,
  query: string,
  page: number,
  pageSize: number,
  includeLivePrice: boolean,
): Promise<StockUniverseResponse> {
  const url = `${API_BASE_URL}/api/stock/universe?market=${encodeURIComponent(market)}&sort=${encodeURIComponent(
    sort,
  )}&query=${encodeURIComponent(query)}&page=${page}&page_size=${pageSize}&live_price=${
    includeLivePrice ? "true" : "false"
  }`;
  const response = await fetch(url);
  const data: unknown = await response.json();

  if (!response.ok) {
    throw new Error(parseErrorMessage(data, "전체 종목 목록을 불러오지 못했습니다."));
  }

  return data as StockUniverseResponse;
}

function buildTradeLink(symbol: string, market: RankingMarketCode, name: string): string {
  const params = new URLSearchParams({
    symbol,
    market,
    name,
  });
  return `/order/manual?${params.toString()}`;
}

export default function StocksPage() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const marketParam = normalizeMarketCode(searchParams.get("market"));

  const [market, setMarket] = useState<RankingMarketCode>(marketParam ?? "KR");
  const [searchInput, setSearchInput] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(DEFAULT_PAGE_SIZE);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [items, setItems] = useState<StockUniverseResponse["items"]>([]);
  const [total, setTotal] = useState(0);
  const [priceSortOrder, setPriceSortOrder] = useState<UniverseSortOrder>("NONE");
  const { favoriteSymbolSet, toggleFavoriteSymbol } = useFavoriteSymbols();

  useEffect(() => {
    const nextMarket = marketParam ?? "KR";
    if (nextMarket !== market) {
      setMarket(nextMarket);
      setPage(1);
    }
  }, [market, marketParam]);

  useEffect(() => {
    let active = true;
    setLoading(true);

    void (async () => {
      try {
        const result = await fetchUniverse(market, priceSortOrder, query, page, pageSize, true);
        if (!active) {
          return;
        }

        setItems(Array.isArray(result.items) ? result.items : []);
        setTotal(typeof result.total === "number" ? result.total : 0);
        setError(null);
      } catch (err) {
        if (!active) {
          return;
        }

        setItems([]);
        setTotal(0);
        setError(err instanceof Error ? err.message : "종목 목록 조회 중 오류가 발생했습니다.");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [market, page, pageSize, priceSortOrder, query]);

  const totalPages = useMemo(() => Math.max(1, Math.ceil(total / pageSize)), [pageSize, total]);

  const formatPriceByMarket = (
    price: number | null,
    currency: "KRW" | "USD" | "HKD" | null,
  ): string => {
    if (price === null) {
      return "-";
    }

    const normalizedCurrency = currency ?? (market === "KR" ? "KRW" : market === "US" ? "USD" : "HKD");
    if (normalizedCurrency === "KRW") {
      return `${Math.round(price).toLocaleString("ko-KR")}원`;
    }
    if (normalizedCurrency === "USD") {
      return `${price.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USD`;
    }
    return `${price.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} HKD`;
  };

  const updateMarketParam = (nextMarket: RankingMarketCode) => {
    const nextParams = new URLSearchParams(searchParams.toString());
    nextParams.set("market", nextMarket);
    router.replace(`${pathname}?${nextParams.toString()}`);
  };

  const handleSearch = (event: FormEvent) => {
    event.preventDefault();
    setQuery(searchInput.trim());
    setPage(1);
  };

  const currentStart = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const currentEnd = total === 0 ? 0 : Math.min(page * pageSize, total);

  return (
    <DashboardShell
      title="전체 종목 목록"
      description="검색과 페이징으로 종목을 찾고 바로 매매 화면으로 이동할 수 있습니다."
      actions={
        <button
          type="button"
          onClick={() => {
            setPage(1);
            setQuery("");
            setSearchInput("");
          }}
          disabled={loading}
        >
          초기화
        </button>
      }
    >
      <section className="panel">
        <div className="ranking-controls">
          <div className="ranking-tabs" role="tablist" aria-label="시장 탭">
            {MARKET_TABS.map((tab) => (
              <button
                key={tab.code}
                type="button"
                role="tab"
                aria-selected={market === tab.code}
                className={market === tab.code ? "ranking-tab ranking-tab-active" : "ranking-tab"}
                onClick={() => {
                  setMarket(tab.code);
                  setPage(1);
                  updateMarketParam(tab.code);
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="ranking-sort-buttons" aria-label="금액 정렬">
            <button
              type="button"
              className={priceSortOrder === "LOW" ? "ranking-sort-button ranking-sort-button-active" : "ranking-sort-button"}
              onClick={() => {
                setPriceSortOrder("LOW");
                setPage(1);
              }}
            >
              금액 낮은 순
            </button>
            <button
              type="button"
              className={priceSortOrder === "HIGH" ? "ranking-sort-button ranking-sort-button-active" : "ranking-sort-button"}
              onClick={() => {
                setPriceSortOrder("HIGH");
                setPage(1);
              }}
            >
              금액 높은 순
            </button>
          </div>
        </div>

        <form onSubmit={handleSearch} className="stock-search-form">
          <input
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="종목명 또는 종목코드 검색"
          />
          <button type="submit" disabled={loading}>
            검색
          </button>
        </form>

        <div className="stock-list-meta-row">
          <p className="muted">
            전체 {total.toLocaleString("ko-KR")}개 중 {currentStart.toLocaleString("ko-KR")}-
            {currentEnd.toLocaleString("ko-KR")} 표시
          </p>
          <label className="stock-page-size">
            페이지 크기
            <select
              value={pageSize}
              onChange={(event) => {
                const next = Number(event.target.value);
                if (Number.isFinite(next) && next > 0) {
                  setPageSize(next);
                  setPage(1);
                }
              }}
            >
              <option value={20}>20</option>
              <option value={30}>30</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
            </select>
          </label>
        </div>

        {loading ? <p className="muted">종목 목록을 불러오는 중입니다...</p> : null}
        {error ? <p className="error">{error}</p> : null}
        {!loading && !error && items.length === 0 ? <p className="muted">검색 결과가 없습니다.</p> : null}

        {!loading && items.length > 0 ? (
          <div className="ranking-table-wrap">
            <table className="ranking-table ranking-table-stock-list">
              <thead>
                <tr>
                  <th>번호</th>
                  <th>종목명</th>
                  <th>종목코드</th>
                  <th>현재가</th>
                  <th>거래</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item, index) => {
                  const normalizedSymbol = item.symbol.toUpperCase();
                  const isFavorite = favoriteSymbolSet.has(normalizedSymbol);

                  return (
                    <tr key={`${market}-${item.symbol}-${index}`}>
                      <td className="ranking-rank">{((page - 1) * pageSize + index + 1).toLocaleString("ko-KR")}</td>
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
                            onClick={() => toggleFavoriteSymbol(item.symbol, item.name)}
                          >
                            {isFavorite ? "★" : "☆"}
                          </button>
                          <p className="ranking-name">{item.name}</p>
                        </div>
                      </td>
                      <td className="stock-code-cell">{item.symbol}</td>
                      <td className="stock-price-cell">{formatPriceByMarket(item.price, item.currency)}</td>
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

        <div className="stock-pagination">
          <button
            type="button"
            onClick={() => setPage((previous) => Math.max(1, previous - 1))}
            disabled={loading || page <= 1}
          >
            이전
          </button>
          <p className="muted">
            {page.toLocaleString("ko-KR")} / {totalPages.toLocaleString("ko-KR")} 페이지
          </p>
          <button
            type="button"
            onClick={() => setPage((previous) => Math.min(totalPages, previous + 1))}
            disabled={loading || page >= totalPages}
          >
            다음
          </button>
        </div>
      </section>
    </DashboardShell>
  );
}
