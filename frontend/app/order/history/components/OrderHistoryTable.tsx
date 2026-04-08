import { OrderHistoryItem } from "../types";

type OrderHistoryTableProps = {
  orders: OrderHistoryItem[];
  favoriteSymbols?: Set<string>;
  onToggleFavoriteSymbol?: (symbol: string) => void;
};

function formatNumber(value: number): string {
  return value.toLocaleString("ko-KR");
}

function formatDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleString("ko-KR", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}

function getStatusClass(status: string): string {
  const normalized = status.toUpperCase();
  if (normalized === "SUCCESS") {
    return "status-pill status-success";
  }

  if (normalized === "FAILED" || normalized === "FAIL") {
    return "status-pill status-failed";
  }

  return "status-pill status-default";
}

function normalizeSymbol(value: string): string {
  return value.trim().toUpperCase();
}

const EMPTY_FAVORITE_SYMBOLS = new Set<string>();

export default function OrderHistoryTable({
  orders,
  favoriteSymbols = EMPTY_FAVORITE_SYMBOLS,
  onToggleFavoriteSymbol,
}: OrderHistoryTableProps) {
  const canToggleFavorite = typeof onToggleFavoriteSymbol === "function";

  if (orders.length === 0) {
    return <p className="muted">주문 내역이 없습니다.</p>;
  }

  return (
    <div className="table-wrap">
      <table className="order-history-table">
        <thead>
          <tr>
            <th>주문 ID</th>
            <th>종목코드</th>
            <th>주문 타입</th>
            <th>수량</th>
            <th>가격</th>
            <th>상태</th>
            <th>메시지</th>
            <th>주문 시간</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => {
            const normalizedSymbol = normalizeSymbol(order.symbol);
            const isFavorite = favoriteSymbols.has(normalizedSymbol);

            return (
              <tr key={order.order_id}>
                <td>{order.order_id}</td>
                <td className="order-symbol-cell">
                  {canToggleFavorite ? (
                    <button
                      type="button"
                      className={
                        isFavorite
                          ? "order-favorite-button order-symbol-star-button order-favorite-button-active"
                          : "order-favorite-button order-symbol-star-button"
                      }
                      aria-pressed={isFavorite}
                      aria-label={
                        isFavorite
                          ? `${order.symbol} 즐겨찾기 해제`
                          : `${order.symbol} 즐겨찾기에 추가`
                      }
                      onClick={() => onToggleFavoriteSymbol?.(order.symbol)}
                    >
                      {isFavorite ? "★" : "☆"}
                    </button>
                  ) : (
                    <span className="order-symbol-star" aria-hidden="true">
                      ☆
                    </span>
                  )}
                  <span>{order.symbol}</span>
                </td>
                <td>{order.order_type}</td>
                <td>{formatNumber(order.quantity)}</td>
                <td>{formatNumber(order.price)}</td>
                <td>
                  <span className={getStatusClass(order.status)}>{order.status.toUpperCase()}</span>
                </td>
                <td>{order.message}</td>
                <td>{formatDate(order.created_at)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
