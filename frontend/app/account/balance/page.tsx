"use client";

import { useEffect, useState } from "react";

import DashboardShell from "../../components/DashboardShell";
import { useFavoriteSymbols } from "../../hooks/useFavoriteSymbols";
import HoldingsTable from "./components/HoldingsTable";
import SummaryCard from "./components/SummaryCard";
import { AccountBalanceResponse } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function AccountBalancePage() {
  const [data, setData] = useState<AccountBalanceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { favoriteSymbolSet, toggleFavoriteSymbol } = useFavoriteSymbols();

  const loadBalance = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/api/account/balance`);
      if (!response.ok) {
        let message = "잔고 조회 중 오류가 발생했습니다.";
        try {
          const errorBody = (await response.json()) as { detail?: string; message?: string };
          message = errorBody.detail ?? errorBody.message ?? message;
        } catch {
          // Keep default message when body is not JSON.
        }

        throw new Error(message);
      }

      const result = (await response.json()) as AccountBalanceResponse;
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "알 수 없는 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadBalance();
  }, []);

  return (
    <DashboardShell
      title="계좌 잔고"
      description="총 자산, 보유 현금, 보유 종목을 확인하는 화면입니다."
      actions={
        <button type="button" onClick={loadBalance} disabled={loading}>
          {loading ? "불러오는 중..." : "새로고침"}
        </button>
      }
    >
      {loading ? <p className="muted">잔고 데이터를 불러오는 중입니다...</p> : null}
      {error ? <p className="error">{error}</p> : null}

      {!loading && data ? (
        <>
          <section className="panel">
            <div className="panel-header">
              <h2 className="panel-title">요약</h2>
            </div>
            <div className="summary-grid">
              <SummaryCard title="총 자산" value={data.total_asset} />
              <SummaryCard title="보유 현금" value={data.cash} />
              <SummaryCard title="평가 손익" value={data.profit_loss} tone="profit" />
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2 className="panel-title">보유 종목</h2>
            </div>
            <HoldingsTable
              holdings={data.holdings}
              favoriteSymbols={favoriteSymbolSet}
              onToggleFavoriteSymbol={toggleFavoriteSymbol}
            />
          </section>
        </>
      ) : null}
    </DashboardShell>
  );
}
