"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import DashboardShell from "../components/DashboardShell";

type MarketCode = "KR" | "US" | "HK";

const FAVORITES_STORAGE_KEY = "order-history.favorite-symbols";

function normalizeSymbol(value: string): string {
  return value.trim().toUpperCase();
}

function parseFavoriteSymbols(raw: string | null): string[] {
  if (!raw) {
    return [];
  }

  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }

    const normalized = parsed
      .filter((item): item is string => typeof item === "string")
      .map((item) => normalizeSymbol(item))
      .filter((item) => item.length > 0);

    return Array.from(new Set(normalized));
  } catch {
    return [];
  }
}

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

export default function FavoritesPage() {
  const [favoriteSymbols, setFavoriteSymbols] = useState<string[]>([]);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const stored = window.localStorage.getItem(FAVORITES_STORAGE_KEY);
    setFavoriteSymbols(parseFavoriteSymbols(stored));
    setReady(true);
  }, []);

  useEffect(() => {
    if (!ready) {
      return;
    }

    window.localStorage.setItem(FAVORITES_STORAGE_KEY, JSON.stringify(favoriteSymbols));
  }, [favoriteSymbols, ready]);

  const items = useMemo(
    () =>
      favoriteSymbols.map((symbol) => ({
        symbol,
        market: inferMarketCode(symbol),
      })),
    [favoriteSymbols],
  );

  const removeFavorite = (symbol: string) => {
    setFavoriteSymbols((previous) => previous.filter((item) => item !== symbol));
  };

  return (
    <DashboardShell
      title="즐겨찾기"
      description="주문 내역에서 별표한 종목을 모아보고 바로 매매 화면으로 이동할 수 있습니다."
      actions={
        favoriteSymbols.length > 0 ? (
          <button
            type="button"
            className="order-history-action-secondary"
            onClick={() => setFavoriteSymbols([])}
          >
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

        {favoriteSymbols.length === 0 ? (
          <p className="muted">아직 즐겨찾기한 종목이 없습니다. 주문 내역에서 별표 버튼을 눌러 추가해보세요.</p>
        ) : (
          <div className="table-wrap">
            <table className="order-history-table">
              <thead>
                <tr>
                  <th>종목코드</th>
                  <th>시장</th>
                  <th>거래</th>
                  <th>삭제</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.symbol}>
                    <td>{item.symbol}</td>
                    <td>{marketLabel(item.market)}</td>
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
                        onClick={() => removeFavorite(item.symbol)}
                      >
                        ★
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </DashboardShell>
  );
}
