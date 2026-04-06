"use client";

import Link from "next/link";
import { FormEvent, useEffect, useMemo, useState } from "react";

import HoldingsTable from "./account/balance/components/HoldingsTable";
import SummaryCard from "./account/balance/components/SummaryCard";
import { AccountBalanceResponse } from "./account/balance/types";
import DashboardShell from "./components/DashboardShell";
import OrderHistoryTable from "./order/history/components/OrderHistoryTable";
import { OrderHistoryItem, OrderHistoryResponse } from "./order/history/types";
import RealtimeRankingSection from "./stock/ranking/components/RealtimeRankingSection";
import { RankingMarketCode, RealtimeStockRankingResponse } from "./stock/ranking/types";

type StockPriceResponse = {
  symbol: string;
  price: number;
};

type WatchStockItem = {
  symbol: string;
  price: number | null;
  error?: string;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const WATCH_SYMBOLS = ["005930", "AAPL", "TSLA"];
const RANKING_REFRESH_INTERVAL_MS = 15000;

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

async function fetchStockPrice(symbol: string): Promise<StockPriceResponse> {
  const response = await fetch(`${API_BASE_URL}/api/stock/price?symbol=${encodeURIComponent(symbol)}`);
  const data: unknown = await response.json();

  if (!response.ok) {
    throw new Error(parseErrorMessage(data, `${symbol} 현재가를 불러오지 못했습니다.`));
  }

  return data as StockPriceResponse;
}

async function fetchAccountBalance(): Promise<AccountBalanceResponse> {
  const response = await fetch(`${API_BASE_URL}/api/account/balance`);
  const data: unknown = await response.json();

  if (!response.ok) {
    throw new Error(parseErrorMessage(data, "잔고 정보를 불러오지 못했습니다."));
  }

  return data as AccountBalanceResponse;
}

async function fetchOrderHistory(): Promise<OrderHistoryItem[]> {
  const response = await fetch(`${API_BASE_URL}/api/order/history`);
  const data: unknown = await response.json();

  if (!response.ok) {
    throw new Error(parseErrorMessage(data, "주문 내역을 불러오지 못했습니다."));
  }

  const result = data as OrderHistoryResponse;
  return Array.isArray(result.orders) ? result.orders : [];
}

async function fetchRealtimeStockRanking(market: RankingMarketCode): Promise<RealtimeStockRankingResponse> {
  const response = await fetch(`${API_BASE_URL}/api/stock/ranking?market=${encodeURIComponent(market)}`);
  const data: unknown = await response.json();

  if (!response.ok) {
    throw new Error(parseErrorMessage(data, "실시간 종목 순위를 불러오지 못했습니다."));
  }

  return data as RealtimeStockRankingResponse;
}

function formatNumber(value: number): string {
  return value.toLocaleString("ko-KR");
}

function getCurrencyBySymbol(symbol: string): "KRW" | "USD" {
  return /^\d{6}$/.test(symbol) ? "KRW" : "USD";
}

function formatPriceByCurrency(symbol: string, price: number): string {
  const currency = getCurrencyBySymbol(symbol);
  if (currency === "USD") {
    return `${formatNumber(price)} USD`;
  }
  return `${formatNumber(price)}원`;
}

function getSymbolLabel(symbol: string): string {
  if (symbol === "005930") {
    return "삼성전자";
  }
  if (symbol === "AAPL") {
    return "애플";
  }
  if (symbol === "TSLA") {
    return "테슬라";
  }
  return symbol;
}

export default function HomePage() {
  const [account, setAccount] = useState<AccountBalanceResponse | null>(null);
  const [orders, setOrders] = useState<OrderHistoryItem[]>([]);
  const [watchItems, setWatchItems] = useState<WatchStockItem[]>([]);
  const [dashboardLoading, setDashboardLoading] = useState(true);
  const [dashboardError, setDashboardError] = useState<string | null>(null);

  const [symbol, setSymbol] = useState("");
  const [lookupLoading, setLookupLoading] = useState(false);
  const [lookupError, setLookupError] = useState<string | null>(null);
  const [lookupResult, setLookupResult] = useState<StockPriceResponse | null>(null);
  const [rankingMarket, setRankingMarket] = useState<RankingMarketCode>("KR");
  const [rankingItems, setRankingItems] = useState<RealtimeStockRankingResponse["items"]>([]);
  const [rankingLoading, setRankingLoading] = useState(true);
  const [rankingError, setRankingError] = useState<string | null>(null);
  const [rankingUpdatedAt, setRankingUpdatedAt] = useState<string | null>(null);

  const recentOrders = useMemo(
    () =>
      [...orders]
        .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
        .slice(0, 5),
    [orders],
  );

  const loadDashboard = async () => {
    setDashboardLoading(true);
    setDashboardError(null);

    const errors: string[] = [];

    try {
      const accountData = await fetchAccountBalance();
      setAccount(accountData);
    } catch (err) {
      setAccount(null);
      errors.push(err instanceof Error ? err.message : "잔고 조회 중 오류가 발생했습니다.");
    }

    try {
      const orderItems = await fetchOrderHistory();
      setOrders(orderItems);
    } catch (err) {
      setOrders([]);
      errors.push(err instanceof Error ? err.message : "주문 내역 조회 중 오류가 발생했습니다.");
    }

    const priceResults = await Promise.all(
      WATCH_SYMBOLS.map(async (watchSymbol): Promise<WatchStockItem> => {
        try {
          const stock = await fetchStockPrice(watchSymbol);
          return { symbol: stock.symbol, price: stock.price };
        } catch (err) {
          return {
            symbol: watchSymbol,
            price: null,
            error: err instanceof Error ? err.message : "현재가 조회 실패",
          };
        }
      }),
    );
    setWatchItems(priceResults);

    if (errors.length > 0) {
      setDashboardError(errors.join(" / "));
    }

    setDashboardLoading(false);
  };

  useEffect(() => {
    void loadDashboard();
  }, []);

  const loadRealtimeRanking = async (
    market: RankingMarketCode,
    options?: {
      silent?: boolean;
    },
  ) => {
    const shouldLoadSilently = options?.silent ?? false;
    if (!shouldLoadSilently) {
      setRankingLoading(true);
    }

    try {
      const ranking = await fetchRealtimeStockRanking(market);
      setRankingItems(Array.isArray(ranking.items) ? ranking.items : []);
      setRankingUpdatedAt(ranking.updated_at);
      setRankingError(null);
    } catch (err) {
      if (!shouldLoadSilently) {
        setRankingItems([]);
      }

      setRankingError(err instanceof Error ? err.message : "실시간 순위를 불러오는 중 오류가 발생했습니다.");
    } finally {
      if (!shouldLoadSilently) {
        setRankingLoading(false);
      }
    }
  };

  useEffect(() => {
    if (dashboardLoading) {
      return;
    }

    void loadRealtimeRanking(rankingMarket);

    const timerId = window.setInterval(() => {
      void loadRealtimeRanking(rankingMarket, { silent: true });
    }, RANKING_REFRESH_INTERVAL_MS);

    return () => {
      window.clearInterval(timerId);
    };
  }, [dashboardLoading, rankingMarket]);

  const handleRefreshAll = async () => {
    await loadDashboard();
    await loadRealtimeRanking(rankingMarket);
  };

  const handleLookup = async (event: FormEvent) => {
    event.preventDefault();

    const normalizedSymbol = symbol.trim().toUpperCase();
    if (!normalizedSymbol) {
      setLookupResult(null);
      setLookupError("종목 코드를 입력해주세요.");
      return;
    }

    setLookupLoading(true);
    setLookupError(null);
    try {
      const result = await fetchStockPrice(normalizedSymbol);
      setLookupResult(result);
    } catch (err) {
      setLookupResult(null);
      setLookupError(err instanceof Error ? err.message : "현재가 조회 중 오류가 발생했습니다.");
    } finally {
      setLookupLoading(false);
    }
  };

  return (
    <DashboardShell
      title="트레이딩 대시보드"
      description="개인용 매매 현황을 한 화면에서 확인하세요."
      actions={
        <button
          type="button"
          onClick={() => {
            void handleRefreshAll();
          }}
          disabled={dashboardLoading || rankingLoading}
        >
          {dashboardLoading || rankingLoading ? "불러오는 중..." : "새로고침"}
        </button>
      }
    >
      {dashboardLoading ? <p className="muted">대시보드 데이터를 불러오는 중입니다...</p> : null}
      {dashboardError ? <p className="error">{dashboardError}</p> : null}

      <RealtimeRankingSection
        market={rankingMarket}
        items={rankingItems}
        loading={rankingLoading}
        error={rankingError}
        updatedAt={rankingUpdatedAt}
        onChangeMarket={setRankingMarket}
      />

      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">계좌 요약</h2>
        </div>
        {account ? (
          <div className="summary-grid">
            <SummaryCard title="총 자산" value={account.total_asset} />
            <SummaryCard title="보유 현금" value={account.cash} />
            <SummaryCard title="평가 손익" value={account.profit_loss} tone="profit" />
          </div>
        ) : (
          <p className="muted">계좌 데이터를 불러오지 못했습니다.</p>
        )}
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">주요 종목 현재가</h2>
        </div>
        <div className="watch-grid">
          {watchItems.map((item) => (
            <article key={item.symbol} className="watch-card">
              <p className="watch-symbol">{getSymbolLabel(item.symbol)}</p>
              <p className="watch-sub">{item.symbol}</p>
              <p className={item.price !== null ? "watch-price" : "watch-price watch-price-error"}>
                {item.price !== null ? formatPriceByCurrency(item.symbol, item.price) : "조회 실패"}
              </p>
            </article>
          ))}
        </div>
      </section>

      <div className="dashboard-split">
        <section className="panel">
          <div className="panel-header">
            <h2 className="panel-title">현재가 조회</h2>
          </div>
          <form onSubmit={handleLookup} className="inline-form">
            <input
              value={symbol}
              onChange={(event) => setSymbol(event.target.value)}
              placeholder="예: 005930"
            />
            <button type="submit" disabled={lookupLoading}>
              {lookupLoading ? "조회 중..." : "조회"}
            </button>
          </form>
          {lookupResult ? (
            <div className="lookup-result">
              <p>
                <strong>{lookupResult.symbol}</strong>
              </p>
              <p>{formatPriceByCurrency(lookupResult.symbol, lookupResult.price)}</p>
            </div>
          ) : (
            <p className="muted">조회 결과가 없습니다.</p>
          )}
          {lookupError ? <p className="error">{lookupError}</p> : null}
        </section>

        <section className="panel">
          <div className="panel-header">
            <h2 className="panel-title">최근 주문 내역</h2>
            <Link href="/order/history">전체 보기</Link>
          </div>
          <OrderHistoryTable orders={recentOrders} />
        </section>
      </div>

      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">보유 종목</h2>
          <Link href="/account/balance">상세 보기</Link>
        </div>
        <HoldingsTable holdings={account?.holdings ?? []} />
      </section>
    </DashboardShell>
  );
}
