"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import OrderHistoryTable from "./components/OrderHistoryTable";
import { OrderHistoryResponse } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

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

export default function OrderHistoryPage() {
  const [orders, setOrders] = useState<OrderHistoryResponse["orders"]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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

  return (
    <main className="container">
      <h1>주문 내역</h1>
      <p className="muted">
        개인용 주문 히스토리 화면입니다. <Link href="/order/manual">수동 주문</Link> /{" "}
        <Link href="/account/balance">계좌 잔고</Link>
      </p>

      {loading && <p className="muted">로딩 중...</p>}
      {error && <p className="error">{error}</p>}

      {!loading && !error && (
        <section>
          <div className="section-header">
            <h2>주문 내역 목록</h2>
            <button type="button" onClick={loadOrderHistory} disabled={loading}>
              새로고침
            </button>
          </div>
          <OrderHistoryTable orders={orders} />
        </section>
      )}
    </main>
  );
}
