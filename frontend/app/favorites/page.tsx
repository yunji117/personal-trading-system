"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import DashboardShell from "../components/DashboardShell";
import { useFavoriteSymbols } from "../hooks/useFavoriteSymbols";

type MarketCode = "KR" | "US" | "HK";
type StockUniverseItem = {
  symbol: string;
  name: string;
};
type StockUniverseResponse = {
  items: StockUniverseItem[];
};
type StockPriceResponse = {
  symbol: string;
  price: number;
  previous_close?: number | null;
  change?: number | null;
  change_rate?: number | null;
  currency?: "KRW" | "USD" | "HKD" | null;
};
type FavoriteQuote = {
  price: number | null;
  previousClose: number | null;
  change: number | null;
  changeRate: number | null;
  updatedAt: number | null;
  error: string | null;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const FAVORITE_QUOTE_REFRESH_INTERVAL_MS = 8000;

function inferMarketCode(symbol: string): MarketCode {
  if (/^\d{6}$/.test(symbol)) {
    return "KR";
  }
  if (/^\d+$/.test(symbol)) {
    return "HK";
  }
  return "US";
}

function marketLabel(market: MarketCode): string {
  if (market === "KR") {
    return "한국";
  }
  if (market === "US") {
    return "미국";
  }
  return "홍콩";
}

function buildTradeLink(symbol: string, market: MarketCode): string {
  const params = new URLSearchParams({
    symbol,
    market,
    name: symbol,
  });
  return `/order/manual?${params.toString()}`;
}

function resolveQuoteSymbol(symbol: string, market: MarketCode): string {
  if (market === "HK" && /^\d+$/.test(symbol)) {
    return `HKS:${symbol}`;
  }
  return symbol;
}

async function fetchSymbolName(symbol: string, market: MarketCode): Promise<string | null> {
  const url = `${API_BASE_URL}/api/stock/universe?market=${encodeURIComponent(
    market,
  )}&sort=NONE&query=${encodeURIComponent(symbol)}&page=1&page_size=20&live_price=false`;

  try {
    const response = await fetch(url);
    if (!response.ok) {
      return null;
    }

    const data = (await response.json()) as StockUniverseResponse;
    const exact = data.items.find((item) => item.symbol.toUpperCase() === symbol.toUpperCase());
    if (exact?.name) {
      return exact.name;
    }

    if (data.items[0]?.name) {
      return data.items[0].name;
    }
    return null;
  } catch {
    return null;
  }
}

async function fetchSymbolPrice(symbol: string, market: MarketCode): Promise<StockPriceResponse> {
  const quoteSymbol = resolveQuoteSymbol(symbol, market);
  const url = `${API_BASE_URL}/api/stock/price?symbol=${encodeURIComponent(quoteSymbol)}`;
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error("현재가 조회 실패");
  }
  return (await response.json()) as StockPriceResponse;
}

function formatPriceByMarket(price: number, market: MarketCode): string {
  if (market === "KR") {
    return `${Math.round(price).toLocaleString("ko-KR")}원`;
  }
  const currency = market === "US" ? "USD" : "HKD";
  return `${price.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`;
}

function formatDeltaByMarket(delta: number, market: MarketCode): string {
  if (market === "KR") {
    return `${Math.abs(Math.round(delta)).toLocaleString("ko-KR")}원`;
  }
  const currency = market === "US" ? "USD" : "HKD";
  return `${Math.abs(delta).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`;
}

export default function FavoritesPage() {
  const {
    favoriteSymbols,
    favoriteSymbolNames,
    removeFavoriteSymbol,
    clearFavoriteSymbols,
    setFavoriteSymbolName,
  } = useFavoriteSymbols();
  const [quotes, setQuotes] = useState<Record<string, FavoriteQuote>>({});
  const [quoteLoading, setQuoteLoading] = useState(false);

  const items = useMemo(
    () =>
      favoriteSymbols.map((symbol) => ({
        symbol,
        market: inferMarketCode(symbol),
        name: favoriteSymbolNames[symbol] ?? "",
      })),
    [favoriteSymbolNames, favoriteSymbols],
  );

  useEffect(() => {
    const missingNameItems = items.filter((item) => item.name.length === 0);
    if (missingNameItems.length === 0) {
      return;
    }

    let active = true;
    void (async () => {
      for (const item of missingNameItems) {
        const resolved = await fetchSymbolName(item.symbol, item.market);
        if (!active) {
          return;
        }

        if (resolved) {
          setFavoriteSymbolName(item.symbol, resolved);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [items, setFavoriteSymbolName]);

  useEffect(() => {
    if (items.length === 0) {
      return;
    }

    let active = true;

    const loadQuotes = async (silent: boolean) => {
      if (!silent) {
        setQuoteLoading(true);
      }

      const results = await Promise.all(
        items.map(async (item) => {
          try {
            const quote = await fetchSymbolPrice(item.symbol, item.market);
            return { symbol: item.symbol, quote, error: null as string | null };
          } catch {
            return { symbol: item.symbol, quote: null as StockPriceResponse | null, error: "현재가 조회 실패" };
          }
        }),
      );

      if (!active) {
        return;
      }

      const updatedAt = Date.now();
      setQuotes((previous) => {
        const next: Record<string, FavoriteQuote> = {};

        for (const item of items) {
          const previousQuote = previous[item.symbol];
          const result = results.find((quote) => quote.symbol === item.symbol);

          if (result?.quote) {
            next[item.symbol] = {
              price: Number(result.quote.price),
              previousClose: result.quote.previous_close ?? null,
              change: result.quote.change ?? null,
              changeRate: result.quote.change_rate ?? null,
              updatedAt,
              error: null,
            };
            continue;
          }

          next[item.symbol] = {
            price: previousQuote?.price ?? null,
            previousClose: previousQuote?.previousClose ?? null,
            change: previousQuote?.change ?? null,
            changeRate: previousQuote?.changeRate ?? null,
            updatedAt: previousQuote?.updatedAt ?? null,
            error: result?.error ?? previousQuote?.error ?? "현재가 조회 실패",
          };
        }

        return next;
      });

      if (!silent) {
        setQuoteLoading(false);
      }
    };

    void loadQuotes(false);
    const timerId = window.setInterval(() => {
      void loadQuotes(true);
    }, FAVORITE_QUOTE_REFRESH_INTERVAL_MS);

    return () => {
      active = false;
      window.clearInterval(timerId);
    };
  }, [items]);

  return (
    <DashboardShell
      title="즐겨찾기"
      description="종목 리스트에서 별표한 종목을 모아보고 실시간 시세와 변동을 확인할 수 있습니다."
      actions={
        favoriteSymbols.length > 0 ? (
          <button type="button" className="order-history-action-secondary" onClick={clearFavoriteSymbols}>
            전체 삭제
          </button>
        ) : null
      }
    >
      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">즐겨찾기 종목</h2>
          <p className="ranking-meta">{favoriteSymbols.length.toLocaleString("ko-KR")}개</p>
        </div>
        <p className="ranking-meta">
          {quoteLoading ? "시세 업데이트 중..." : "변동은 전일 종가 대비 기준입니다."}
        </p>

        {favoriteSymbols.length === 0 ? (
          <p className="muted">아직 즐겨찾기한 종목이 없습니다. 주문 내역에서 별표 버튼을 눌러 추가해보세요.</p>
        ) : (
          <div className="table-wrap">
            <table className="order-history-table">
              <thead>
                <tr>
                  <th>종목명</th>
                  <th>종목코드</th>
                  <th>시장</th>
                  <th>현재가</th>
                  <th>변동(기준)</th>
                  <th>거래</th>
                  <th>삭제</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const quote = quotes[item.symbol];
                  const livePrice = quote?.price ?? null;
                  const diff = quote?.change ?? null;
                  const rate = quote?.changeRate ?? null;
                  const isPositive = diff !== null && diff > 0;
                  const isNegative = diff !== null && diff < 0;
                  const signPrefix = isPositive ? "+" : isNegative ? "-" : "";

                  return (
                    <tr key={item.symbol}>
                      <td>{item.name || "-"}</td>
                      <td>{item.symbol}</td>
                      <td>{marketLabel(item.market)}</td>
                      <td className="favorite-price-cell">
                        {livePrice !== null ? (
                          formatPriceByMarket(livePrice, item.market)
                        ) : quote?.error ? (
                          <span className="favorite-price-error">-</span>
                        ) : (
                          "-"
                        )}
                      </td>
                      <td className="favorite-change-cell">
                        {diff === null || rate === null ? (
                          "-"
                        ) : (
                          <span className={isPositive ? "positive" : isNegative ? "negative" : undefined}>
                            {signPrefix}
                            {formatDeltaByMarket(diff, item.market)} ({rate > 0 ? "+" : ""}
                            {rate.toFixed(2)}%)
                          </span>
                        )}
                      </td>
                      <td>
                        <Link href={buildTradeLink(item.symbol, item.market)} className="ranking-trade-link">
                          매매
                        </Link>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="order-favorite-button order-favorite-button-active"
                          aria-label={`${item.symbol} 즐겨찾기에서 제거`}
                          onClick={() => removeFavoriteSymbol(item.symbol)}
                        >
                          ★
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </DashboardShell>
  );
}
