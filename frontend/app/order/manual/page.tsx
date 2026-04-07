"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";

import DashboardShell from "../../components/DashboardShell";
import { RankingMarketCode } from "../../stock/ranking/types";

type OrderType = "BUY" | "SELL";

type OrderPayload = {
  symbol: string;
  order_type: OrderType;
  quantity: number;
  price: number;
};

type StockPriceResponse = {
  symbol: string;
  price: number;
};

type PricePoint = {
  timestamp: number;
  price: number;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const QUOTE_REFRESH_INTERVAL_MS = 5000;
const CHART_POINT_LIMIT = 60;

const MARKET_OPTIONS: Array<{ code: RankingMarketCode; label: string }> = [
  { code: "KR", label: "한국" },
  { code: "US", label: "미국" },
  { code: "HK", label: "홍콩" },
];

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

function parseTextParam(value: string | null): string | null {
  if (!value) {
    return null;
  }

  const normalized = value.trim();
  return normalized ? normalized : null;
}

function normalizeMarketCode(value: string | null): RankingMarketCode | null {
  if (!value) {
    return null;
  }

  const normalized = value.trim().toUpperCase();
  if (normalized === "KR" || normalized === "US" || normalized === "HK") {
    return normalized;
  }

  return null;
}

function inferMarketCode(symbol: string): RankingMarketCode {
  if (/^\d{6}$/.test(symbol)) {
    return "KR";
  }
  if (/^\d+$/.test(symbol)) {
    return "HK";
  }
  return "US";
}

function resolveQuoteSymbol(symbol: string, market: RankingMarketCode): string {
  if (market === "HK") {
    return `HKS:${symbol}`;
  }
  if (market === "US") {
    return symbol;
  }
  return symbol;
}

async function fetchStockPrice(symbol: string): Promise<StockPriceResponse> {
  const response = await fetch(`${API_BASE_URL}/api/stock/price?symbol=${encodeURIComponent(symbol)}`);
  const data: unknown = await response.json();

  if (!response.ok) {
    throw new Error(getErrorMessage(data));
  }

  return data as StockPriceResponse;
}

function formatPrice(value: number, market: RankingMarketCode): string {
  if (market === "KR") {
    return `${Math.round(value).toLocaleString("ko-KR")}원`;
  }

  const currency = market === "US" ? "USD" : "HKD";
  return `${value.toLocaleString("en-US", { maximumFractionDigits: 2, minimumFractionDigits: 2 })} ${currency}`;
}

function formatTime(value: number | null): string {
  if (!value) {
    return "-";
  }

  const date = new Date(value);
  return date.toLocaleTimeString("ko-KR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}

function buildLinePath(points: PricePoint[], width: number, height: number, padding: number): string {
  if (points.length === 0) {
    return "";
  }

  const values = points.map((point) => point.price);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = Math.max(max - min, 1);

  return points
    .map((point, index) => {
      const x =
        points.length === 1
          ? width / 2
          : padding + (index / (points.length - 1)) * (width - padding * 2);
      const y = height - padding - ((point.price - min) / range) * (height - padding * 2);
      return `${index === 0 ? "M" : "L"} ${x.toFixed(2)} ${y.toFixed(2)}`;
    })
    .join(" ");
}

export default function ManualOrderPage() {
  const searchParams = useSearchParams();
  const querySymbol = parseTextParam(searchParams.get("symbol"));
  const queryName = parseTextParam(searchParams.get("name"));
  const queryMarket = normalizeMarketCode(searchParams.get("market"));

  const [symbol, setSymbol] = useState("");
  const [symbolName, setSymbolName] = useState<string | null>(null);
  const [marketCode, setMarketCode] = useState<RankingMarketCode>("KR");
  const [orderType, setOrderType] = useState<OrderType>("BUY");
  const [quantity, setQuantity] = useState("");
  const [price, setPrice] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<unknown>(null);

  const [quoteLoading, setQuoteLoading] = useState(false);
  const [quoteError, setQuoteError] = useState<string | null>(null);
  const [livePrice, setLivePrice] = useState<number | null>(null);
  const [quoteUpdatedAt, setQuoteUpdatedAt] = useState<number | null>(null);
  const [priceSeries, setPriceSeries] = useState<PricePoint[]>([]);

  useEffect(() => {
    if (!querySymbol) {
      return;
    }

    const normalizedSymbol = querySymbol.toUpperCase();
    setSymbol(normalizedSymbol);
    setSymbolName(queryName);
    setMarketCode(queryMarket ?? inferMarketCode(normalizedSymbol));
    setPrice("");
    setPriceSeries([]);
    setResult(null);
    setError(null);
  }, [queryMarket, queryName, querySymbol]);

  const normalizedSymbol = symbol.trim().toUpperCase();
  const canPlaceRealOrder = marketCode === "KR" && /^\d{6}$/.test(normalizedSymbol);

  const chartLinePath = useMemo(() => buildLinePath(priceSeries, 760, 280, 24), [priceSeries]);

  const chartAreaPath = useMemo(() => {
    if (!chartLinePath || priceSeries.length === 0) {
      return "";
    }

    const width = 760;
    const height = 280;
    const padding = 24;
    const firstX = priceSeries.length === 1 ? width / 2 : padding;
    const lastX = priceSeries.length === 1 ? width / 2 : width - padding;
    return `${chartLinePath} L ${lastX.toFixed(2)} ${(height - padding).toFixed(2)} L ${firstX.toFixed(
      2,
    )} ${(height - padding).toFixed(2)} Z`;
  }, [chartLinePath, priceSeries]);

  const quoteDelta = useMemo(() => {
    if (priceSeries.length < 2) {
      return null;
    }

    const first = priceSeries[0].price;
    const latest = priceSeries[priceSeries.length - 1].price;
    if (first === 0) {
      return null;
    }

    const diff = latest - first;
    const rate = (diff / first) * 100;
    return {
      diff,
      rate,
    };
  }, [priceSeries]);

  useEffect(() => {
    if (!normalizedSymbol) {
      setLivePrice(null);
      setQuoteError(null);
      setQuoteLoading(false);
      setPriceSeries([]);
      return;
    }

    let active = true;

    const loadQuote = async (silent: boolean) => {
      if (!silent) {
        setQuoteLoading(true);
      }

      try {
        const quoteSymbol = resolveQuoteSymbol(normalizedSymbol, marketCode);
        const quote = await fetchStockPrice(quoteSymbol);
        if (!active) {
          return;
        }

        const now = Date.now();
        setLivePrice(quote.price);
        setQuoteUpdatedAt(now);
        setQuoteError(null);
        setPriceSeries((previous) => {
          const next = [...previous, { timestamp: now, price: quote.price }];
          return next.slice(-CHART_POINT_LIMIT);
        });
        setPrice((previousPrice) => (previousPrice.trim() ? previousPrice : String(quote.price)));
      } catch (err) {
        if (!active) {
          return;
        }
        setQuoteError(err instanceof Error ? err.message : "현재가 조회 중 오류가 발생했습니다.");
      } finally {
        if (active && !silent) {
          setQuoteLoading(false);
        }
      }
    };

    void loadQuote(false);

    const timerId = window.setInterval(() => {
      void loadQuote(true);
    }, QUOTE_REFRESH_INTERVAL_MS);

    return () => {
      active = false;
      window.clearInterval(timerId);
    };
  }, [marketCode, normalizedSymbol]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();

    const quantityValue = Number(quantity);
    const priceValue = Number(price);

    if (!normalizedSymbol) {
      setError("종목 코드를 입력해주세요.");
      setResult(null);
      return;
    }

    if (!canPlaceRealOrder) {
      setError("현재 주문 API는 국내주식(6자리 종목코드) 매수/매도만 지원합니다.");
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
    <DashboardShell
      title="종목 매매"
      description="종목을 선택하고 실시간 가격 흐름을 확인하면서 매수/매도 주문을 실행합니다."
    >
      <div className="trade-layout">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">실시간 시세</h2>
              <p className="trade-sub-title">{symbolName ?? "종목명을 선택하세요"}</p>
            </div>
            <div className="trade-badge-row">
              <span className="trade-market-badge">{MARKET_OPTIONS.find((item) => item.code === marketCode)?.label}</span>
              <span className="trade-live-badge">{quoteLoading ? "업데이트 중" : "실시간"}</span>
            </div>
          </div>

          <div className="trade-quote-grid">
            <article className="trade-quote-card">
              <p className="trade-quote-label">종목코드</p>
              <p className="trade-quote-value">{normalizedSymbol || "-"}</p>
            </article>
            <article className="trade-quote-card">
              <p className="trade-quote-label">현재가</p>
              <p className="trade-quote-value trade-quote-value-strong">
                {livePrice !== null ? formatPrice(livePrice, marketCode) : "-"}
              </p>
            </article>
            <article className="trade-quote-card">
              <p className="trade-quote-label">구간 변동률</p>
              <p
                className={
                  quoteDelta
                    ? quoteDelta.rate > 0
                      ? "trade-quote-value positive"
                      : quoteDelta.rate < 0
                        ? "trade-quote-value negative"
                        : "trade-quote-value"
                    : "trade-quote-value"
                }
              >
                {quoteDelta ? `${quoteDelta.rate > 0 ? "+" : ""}${quoteDelta.rate.toFixed(2)}%` : "-"}
              </p>
            </article>
            <article className="trade-quote-card">
              <p className="trade-quote-label">업데이트 시간</p>
              <p className="trade-quote-value">{formatTime(quoteUpdatedAt)}</p>
            </article>
          </div>

          <div className="price-chart-wrap">
            {priceSeries.length > 0 ? (
              <svg className="price-chart-svg" viewBox="0 0 760 280" role="img" aria-label="종목 가격 추이">
                <defs>
                  <linearGradient id="priceAreaGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="rgba(93, 141, 255, 0.35)" />
                    <stop offset="100%" stopColor="rgba(93, 141, 255, 0.04)" />
                  </linearGradient>
                </defs>
                <rect x="0" y="0" width="760" height="280" className="price-chart-bg" />
                <path d={chartAreaPath} className="price-chart-area" />
                <path d={chartLinePath} className="price-chart-line" />
              </svg>
            ) : (
              <p className="muted">가격 데이터를 기다리는 중입니다...</p>
            )}
          </div>

          {quoteError ? <p className="error">{quoteError}</p> : null}
        </section>

        <section className="panel">
          <div className="panel-header">
            <h2 className="panel-title">매수 / 매도 주문</h2>
          </div>

          {!canPlaceRealOrder ? (
            <p className="trade-warning">
              현재 서버의 실주문 API는 국내주식(6자리 종목코드)만 지원합니다. 해외 종목은 시세 확인만 가능합니다.
            </p>
          ) : null}

          <form onSubmit={handleSubmit} className="trade-order-form">
            <div className="field">
              <label htmlFor="marketCode">시장</label>
              <select
                id="marketCode"
                value={marketCode}
                onChange={(event) => setMarketCode(event.target.value as RankingMarketCode)}
              >
                {MARKET_OPTIONS.map((option) => (
                  <option key={option.code} value={option.code}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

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

            <button
              type="button"
              className="trade-secondary-button"
              onClick={() => {
                if (livePrice !== null) {
                  setPrice(String(Math.max(1, Math.round(livePrice))));
                }
              }}
              disabled={livePrice === null}
            >
              현재가 반영
            </button>

            <button type="submit" disabled={loading || !canPlaceRealOrder}>
              {loading ? "주문 처리 중..." : "주문 실행"}
            </button>
          </form>

          {loading ? <p className="muted">주문 처리 중입니다...</p> : null}
          {error ? <p className="error">{error}</p> : null}
        </section>
      </div>

      <section className="panel">
        <div className="panel-header">
          <h2 className="panel-title">주문 결과</h2>
        </div>
        {result ? <pre>{JSON.stringify(result, null, 2)}</pre> : <p className="muted">주문 결과가 없습니다.</p>}
      </section>
    </DashboardShell>
  );
}
