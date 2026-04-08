"use client";

import Link from "next/link";
import { useEffect, useMemo } from "react";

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

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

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

export default function FavoritesPage() {
  const {
    favoriteSymbols,
    favoriteSymbolNames,
    removeFavoriteSymbol,
    clearFavoriteSymbols,
    setFavoriteSymbolName,
  } = useFavoriteSymbols();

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

  return (
    <DashboardShell
      title="즐겨찾기"
      description="종목 리스트에서 별표한 종목을 모아보고 바로 매매 화면으로 이동할 수 있습니다."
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
                  <th>거래</th>
                  <th>삭제</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.symbol}>
                    <td>{item.name || "-"}</td>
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
                        onClick={() => removeFavoriteSymbol(item.symbol)}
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
