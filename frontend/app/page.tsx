"use client";

import { FormEvent, useState } from "react";

type PriceResponse = {
  symbol: string;
  price: number;
  currency: string;
  as_of: string;
};

type BalanceResponse = {
  cash: number;
  holdings: Record<string, number>;
  total_asset_value: number;
  currency: string;
};

type OrderResponse = {
  order_id: string;
  side: "buy" | "sell";
  symbol: string;
  quantity: number;
  price: number;
  status: "filled" | "rejected";
  reason?: string | null;
  created_at: string;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function requestJson<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Request failed");
  }

  return (await response.json()) as T;
}

export default function HomePage() {
  const [symbol, setSymbol] = useState("AAPL");
  const [priceData, setPriceData] = useState<PriceResponse | null>(null);
  const [balanceData, setBalanceData] = useState<BalanceResponse | null>(null);
  const [lastOrder, setLastOrder] = useState<OrderResponse | null>(null);
  const [lookupOrderId, setLookupOrderId] = useState("");
  const [lookupOrder, setLookupOrder] = useState<OrderResponse | null>(null);
  const [orderForm, setOrderForm] = useState({
    side: "buy" as "buy" | "sell",
    symbol: "AAPL",
    quantity: 1,
    price: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (action: () => Promise<void>) => {
    setLoading(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  const handlePrice = async (event: FormEvent) => {
    event.preventDefault();
    await run(async () => {
      const data = await requestJson<PriceResponse>(`/api/v1/price/${symbol}`);
      setPriceData(data);
    });
  };

  const handleBalance = async () => {
    await run(async () => {
      const data = await requestJson<BalanceResponse>("/api/v1/account/balance");
      setBalanceData(data);
    });
  };

  const handleOrder = async (event: FormEvent) => {
    event.preventDefault();
    await run(async () => {
      const path = orderForm.side === "buy" ? "/api/v1/orders/buy" : "/api/v1/orders/sell";
      const payload = {
        symbol: orderForm.symbol,
        quantity: Number(orderForm.quantity),
        ...(orderForm.price ? { price: Number(orderForm.price) } : {}),
      };

      const data = await requestJson<OrderResponse>(path, {
        method: "POST",
        body: JSON.stringify(payload),
      });

      setLastOrder(data);
      setLookupOrderId(data.order_id);
    });
  };

  const handleLookup = async (event: FormEvent) => {
    event.preventDefault();
    await run(async () => {
      const data = await requestJson<OrderResponse>(`/api/v1/orders/${lookupOrderId}`);
      setLookupOrder(data);
    });
  };

  return (
    <main className="container">
      <h1>Personal Trading MVP</h1>
      <p className="muted">Single-user manual trading workflow skeleton</p>

      <section>
        <h2>1) Current Price</h2>
        <form onSubmit={handlePrice} className="row">
          <input
            value={symbol}
            onChange={(event) => setSymbol(event.target.value.toUpperCase())}
            placeholder="Ticker (e.g. AAPL)"
          />
          <button type="submit" disabled={loading}>
            Get Price
          </button>
        </form>
        {priceData && <pre>{JSON.stringify(priceData, null, 2)}</pre>}
      </section>

      <section>
        <h2>2) Account Balance</h2>
        <button onClick={handleBalance} disabled={loading}>
          Get Balance
        </button>
        {balanceData && <pre>{JSON.stringify(balanceData, null, 2)}</pre>}
      </section>

      <section>
        <h2>3) Manual Buy/Sell</h2>
        <form onSubmit={handleOrder} className="grid">
          <select
            value={orderForm.side}
            onChange={(event) =>
              setOrderForm((prev) => ({ ...prev, side: event.target.value as "buy" | "sell" }))
            }
          >
            <option value="buy">Buy</option>
            <option value="sell">Sell</option>
          </select>
          <input
            value={orderForm.symbol}
            onChange={(event) =>
              setOrderForm((prev) => ({ ...prev, symbol: event.target.value.toUpperCase() }))
            }
            placeholder="Ticker"
          />
          <input
            type="number"
            min={1}
            value={orderForm.quantity}
            onChange={(event) =>
              setOrderForm((prev) => ({ ...prev, quantity: Number(event.target.value) }))
            }
            placeholder="Quantity"
          />
          <input
            type="number"
            min={0}
            step="0.01"
            value={orderForm.price}
            onChange={(event) => setOrderForm((prev) => ({ ...prev, price: event.target.value }))}
            placeholder="Limit Price (optional)"
          />
          <button type="submit" disabled={loading}>
            Submit Order
          </button>
        </form>
        {lastOrder && <pre>{JSON.stringify(lastOrder, null, 2)}</pre>}
      </section>

      <section>
        <h2>4) Order Result Lookup</h2>
        <form onSubmit={handleLookup} className="row">
          <input
            value={lookupOrderId}
            onChange={(event) => setLookupOrderId(event.target.value)}
            placeholder="Order ID"
          />
          <button type="submit" disabled={loading || !lookupOrderId}>
            Check Order
          </button>
        </form>
        {lookupOrder && <pre>{JSON.stringify(lookupOrder, null, 2)}</pre>}
      </section>

      {error && <p className="error">Error: {error}</p>}
    </main>
  );
}
