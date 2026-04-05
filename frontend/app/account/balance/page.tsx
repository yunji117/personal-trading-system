"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import HoldingsTable from "./components/HoldingsTable";
import SummaryCard from "./components/SummaryCard";
import { AccountBalanceResponse } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function AccountBalancePage() {
  const [data, setData] = useState<AccountBalanceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadBalance = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/api/account/balance`);
      if (!response.ok) {
        let message = "잔고 조회 중 오류가 발생했습니다.";
        try {
          const errorBody = (await response.json()) as { detail?: string };
          message = errorBody.detail ?? message;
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
    <main className="container">
      <h1>계좌 잔고 대시보드</h1>
      <p className="muted">
        개인용 계좌 현황입니다. <Link href="/">현재가 조회 페이지로 이동</Link>
      </p>

      {loading && <p className="muted">로딩 중...</p>}
      {error && <p className="error">{error}</p>}

      {!loading && data && (
        <>
          <section>
            <h2>요약</h2>
            <div className="summary-grid">
              <SummaryCard title="총 자산" value={data.total_asset} />
              <SummaryCard title="보유 현금" value={data.cash} />
              <SummaryCard title="평가 손익" value={data.profit_loss} tone="profit" />
            </div>
          </section>

          <section>
            <div className="section-header">
              <h2>보유 종목</h2>
              <button type="button" onClick={loadBalance} disabled={loading}>
                새로고침
              </button>
            </div>
            <HoldingsTable holdings={data.holdings} />
          </section>
        </>
      )}
    </main>
  );
}
