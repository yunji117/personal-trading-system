"use client";

import { useEffect, useMemo, useState } from "react";

import DashboardShell from "../../../components/DashboardShell";
import { useFavoriteSymbols } from "../../../hooks/useFavoriteSymbols";
import HoldingsTable from "../components/HoldingsTable";
import SummaryCard from "../components/SummaryCard";
import { AccountBalanceResponse } from "../types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function isUsSymbol(symbol: string): boolean {
  return /^[A-Z.\-]+$/.test(symbol.trim().toUpperCase());
}

export default function UsAccountBalancePage() {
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
        let message = "미국 계좌 잔고 조회 중 오류가 발생했습니다.";
        try {
          const errorBody = (await response.json()) as { detail?: string; message?: string };
          message = errorBody.detail ?? errorBody.message ?? message;
        } catch {
          // Keep default message.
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

  const usHoldings = useMemo(() => {
    if (!data) {
      return [];
    }

    return data.holdings.filter((holding) => isUsSymbol(holding.symbol));
  }, [data]);

  const usAsset = useMemo(
    () => usHoldings.reduce((acc, item) => acc + item.current_price * item.quantity, 0),
    [usHoldings],
  );
  const usProfitLoss = useMemo(
    () => usHoldings.reduce((acc, item) => acc + item.profit_loss, 0),
    [usHoldings],
  );

  return (
    <DashboardShell
      title="미국 계좌잔고"
      description="미국 종목 보유 현황을 분리해서 확인합니다."
      actions={
        <button type="button" onClick={loadBalance} disabled={loading}>
          {loading ? "불러오는 중..." : "새로고침"}
        </button>
      }
    >
      {loading ? <p className="muted">미국 계좌 데이터를 불러오는 중입니다...</p> : null}
      {error ? <p className="error">{error}</p> : null}

      {!loading && !error ? (
        <>
          <section className="panel">
            <div className="panel-header">
              <h2 className="panel-title">요약</h2>
            </div>
            <div className="summary-grid">
              <SummaryCard title="보유 평가금액" value={usAsset} />
              <SummaryCard title="보유 종목 수" value={usHoldings.length} />
              <SummaryCard title="평가 손익" value={usProfitLoss} tone="profit" />
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2 className="panel-title">보유 종목</h2>
            </div>
            <HoldingsTable
              holdings={usHoldings}
              favoriteSymbols={favoriteSymbolSet}
              onToggleFavoriteSymbol={toggleFavoriteSymbol}
            />
          </section>
        </>
      ) : null}
    </DashboardShell>
  );
}
