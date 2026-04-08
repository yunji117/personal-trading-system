"use client";

import { useEffect, useMemo, useState } from "react";

import DashboardShell from "../../components/DashboardShell";
import OrderHistoryTable from "./components/OrderHistoryTable";
import { OrderHistoryResponse } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const ORDER_HISTORY_FAVORITES_STORAGE_KEY = "order-history.favorite-symbols";

function getErrorMessage(data: unknown): string {
  if (typeof data === "object" && data !== null) {
    if ("detail" in data && typeof (data as { detail?: unknown }).detail === "string") {
      return (data as { detail: string }).detail;
    }

    if ("message" in data && typeof (data as { message?: unknown }).message === "string") {
      return (data as { message: string }).message;
    }
  }

  return "주문 내역 조회 중 오류가 발생했습니다.";
}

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

export default function OrderHistoryPage() {
  const [orders, setOrders] = useState<OrderHistoryResponse["orders"]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [favoriteSymbols, setFavoriteSymbols] = useState<string[]>([]);
  const [favoriteSymbolsReady, setFavoriteSymbolsReady] = useState(false);
  const [showFavoriteList, setShowFavoriteList] = useState(false);
  const favoriteSymbolSet = useMemo(() => new Set(favoriteSymbols), [favoriteSymbols]);

  const loadOrderHistory = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/api/order/history`);
      const data: unknown = await response.json();

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      const result = data as OrderHistoryResponse;
      setOrders(Array.isArray(result.orders) ? result.orders : []);
    } catch (err) {
      setOrders([]);
      setError(err instanceof Error ? err.message : "알 수 없는 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadOrderHistory();
  }, []);

  useEffect(() => {
    const stored = window.localStorage.getItem(ORDER_HISTORY_FAVORITES_STORAGE_KEY);
    setFavoriteSymbols(parseFavoriteSymbols(stored));
    setFavoriteSymbolsReady(true);
  }, []);

  useEffect(() => {
    if (!favoriteSymbolsReady) {
      return;
    }

    window.localStorage.setItem(ORDER_HISTORY_FAVORITES_STORAGE_KEY, JSON.stringify(favoriteSymbols));
  }, [favoriteSymbols, favoriteSymbolsReady]);

  const toggleFavoriteSymbol = (symbol: string) => {
    const normalized = normalizeSymbol(symbol);
    if (!normalized) {
      return;
    }

    setFavoriteSymbols((previous) =>
      previous.includes(normalized) ? previous.filter((item) => item !== normalized) : [...previous, normalized],
    );
  };

  return (
    <DashboardShell
      title="주문 내역"
      description="최근 주문 실행 결과를 확인하세요."
      actions={
        <>
          <button type="button" onClick={loadOrderHistory} disabled={loading}>
            {loading ? "불러오는 중..." : "새로고침"}
          </button>
          <button
            type="button"
            className="order-history-action-secondary"
            onClick={() => setShowFavoriteList((previous) => !previous)}
          >
            {showFavoriteList ? "즐겨찾기 목록 닫기" : `즐겨찾기 목록 (${favoriteSymbols.length})`}
          </button>
        </>
      }
    >
      {loading ? <p className="muted">주문 내역을 불러오는 중입니다...</p> : null}
      {error ? <p className="error">{error}</p> : null}

      {!loading && !error ? (
        <section className="panel">
          <div className="panel-header">
            <h2 className="panel-title">주문 목록</h2>
          </div>
          {showFavoriteList ? (
            <div className="order-favorite-list">
              <p className="order-favorite-list-title">즐겨찾기 종목 {favoriteSymbols.length.toLocaleString("ko-KR")}개</p>
              {favoriteSymbols.length === 0 ? (
                <p className="muted">별표를 눌러 자주 보는 종목을 즐겨찾기에 추가해보세요.</p>
              ) : (
                <div className="order-favorite-chip-wrap">
                  {favoriteSymbols.map((symbol) => (
                    <button
                      key={symbol}
                      type="button"
                      className="order-favorite-chip"
                      onClick={() => toggleFavoriteSymbol(symbol)}
                      aria-label={`${symbol} 즐겨찾기에서 제거`}
                    >
                      ★ {symbol}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : null}
          <OrderHistoryTable
            orders={orders}
            favoriteSymbols={favoriteSymbolSet}
            onToggleFavoriteSymbol={toggleFavoriteSymbol}
          />
        </section>
      ) : null}
    </DashboardShell>
  );
}
