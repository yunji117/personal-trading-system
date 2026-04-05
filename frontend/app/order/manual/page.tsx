"use client";

import { FormEvent, useState } from "react";

import DashboardShell from "../../components/DashboardShell";

type OrderType = "BUY" | "SELL";

type OrderPayload = {
  symbol: string;
  order_type: OrderType;
  quantity: number;
  price: number;
};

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

  return "주문 처리 중 오류가 발생했습니다.";
}

export default function ManualOrderPage() {
  const [symbol, setSymbol] = useState("");
  const [orderType, setOrderType] = useState<OrderType>("BUY");
  const [quantity, setQuantity] = useState("");
  const [price, setPrice] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<unknown>(null);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();

    const normalizedSymbol = symbol.trim().toUpperCase();
    const quantityValue = Number(quantity);
    const priceValue = Number(price);

    if (!normalizedSymbol) {
      setError("종목 코드를 입력해주세요.");
      setResult(null);
      return;
    }

    if (!Number.isFinite(quantityValue) || quantityValue <= 0) {
      setError("수량은 0보다 큰 값이어야 합니다.");
      setResult(null);
      return;
    }

    if (!Number.isInteger(quantityValue)) {
      setError("수량은 정수로 입력해주세요.");
      setResult(null);
      return;
    }

    if (!Number.isFinite(priceValue) || priceValue <= 0) {
      setError("가격은 0보다 큰 값이어야 합니다.");
      setResult(null);
      return;
    }

    const payload: OrderPayload = {
      symbol: normalizedSymbol,
      order_type: orderType,
      quantity: quantityValue,
      price: priceValue,
    };

    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/api/order`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      const data: unknown = await response.json();

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      setResult(data);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "알 수 없는 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardShell title="수동 주문" description="매수/매도 주문을 직접 실행합니다.">
      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">주문 입력</h2>
        </div>
        <form onSubmit={handleSubmit} className="order-form-grid">
          <div className="field">
            <label htmlFor="symbol">종목 코드</label>
            <input
              id="symbol"
              value={symbol}
              onChange={(event) => setSymbol(event.target.value)}
              placeholder="예: 005930"
            />
          </div>

          <div className="field">
            <label htmlFor="orderType">주문 타입</label>
            <select
              id="orderType"
              value={orderType}
              onChange={(event) => setOrderType(event.target.value as OrderType)}
            >
              <option value="BUY">BUY</option>
              <option value="SELL">SELL</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="quantity">수량</label>
            <input
              id="quantity"
              type="number"
              min={1}
              step={1}
              value={quantity}
              onChange={(event) => setQuantity(event.target.value)}
              placeholder="예: 3"
            />
          </div>

          <div className="field">
            <label htmlFor="price">가격</label>
            <input
              id="price"
              type="number"
              min={1}
              step={1}
              value={price}
              onChange={(event) => setPrice(event.target.value)}
              placeholder="예: 72000"
            />
          </div>

          <button type="submit" disabled={loading}>
            {loading ? "주문 처리 중..." : "주문 실행"}
          </button>
        </form>

        {loading ? <p className="muted">주문 처리 중입니다...</p> : null}
        {error ? <p className="error">{error}</p> : null}
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">주문 결과</h2>
        </div>
        {result ? <pre>{JSON.stringify(result, null, 2)}</pre> : <p className="muted">주문 결과가 없습니다.</p>}
      </section>
    </DashboardShell>
  );
}
