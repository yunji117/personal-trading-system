"use client";

import { FormEvent, useState } from "react";

type StockPriceResponse = {
  symbol: string;
  price: number;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function HomePage() {
  const [symbol, setSymbol] = useState("");
  const [result, setResult] = useState<StockPriceResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    const normalizedSymbol = symbol.trim().toUpperCase();

    if (!normalizedSymbol) {
      setResult(null);
      setError("종목 코드를 입력해주세요.");
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const response = await fetch(
        `${API_BASE_URL}/api/stock/price?symbol=${encodeURIComponent(normalizedSymbol)}`,
      );

      const data: unknown = await response.json();
      if (!response.ok) {
        const detail =
          typeof data === "object" &&
          data !== null &&
          "detail" in data &&
          typeof (data as { detail?: unknown }).detail === "string"
            ? (data as { detail: string }).detail
            : "가격 조회 중 오류가 발생했습니다.";

        throw new Error(detail);
      }

      setResult(data as StockPriceResponse);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "알 수 없는 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="container">
      <h1>Stock Price Lookup</h1>
      <p className="muted">종목 코드를 입력하고 현재가를 조회하세요.</p>

      <section>
        <h2>현재가 조회</h2>
        <form onSubmit={handleSubmit} className="row">
          <input
            value={symbol}
            onChange={(event) => setSymbol(event.target.value)}
            placeholder="예: 005930, AAPL, TSLA"
          />
          <button type="submit" disabled={loading}>
            {loading ? "조회 중..." : "조회"}
          </button>
        </form>

        <h3>조회 결과</h3>
        {result ? (
          <pre>{JSON.stringify(result, null, 2)}</pre>
        ) : (
          <p className="muted">결과가 없습니다.</p>
        )}

        <h3>에러 메시지</h3>
        {error ? <p className="error">{error}</p> : <p className="muted">에러가 없습니다.</p>}
      </section>
    </main>
  );
}
