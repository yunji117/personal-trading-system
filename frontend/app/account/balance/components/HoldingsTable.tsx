import { Holding } from "../types";

type HoldingsTableProps = {
  holdings: Holding[];
  favoriteSymbols?: Set<string>;
  onToggleFavoriteSymbol?: (symbol: string, name?: string) => void;
};

function formatNumber(value: number): string {
  return value.toLocaleString("ko-KR");
}

export default function HoldingsTable({
  holdings,
  favoriteSymbols = new Set<string>(),
  onToggleFavoriteSymbol,
}: HoldingsTableProps) {
  const canToggleFavorite = typeof onToggleFavoriteSymbol === "function";

  if (holdings.length === 0) {
    return <p className="muted">보유 종목이 없습니다.</p>;
  }

  return (
    <div className="table-wrap">
      <table className="holdings-table">
        <thead>
          <tr>
            <th>종목명</th>
            <th>종목코드</th>
            <th>보유 수량</th>
            <th>평균 매수가</th>
            <th>현재가</th>
            <th>종목별 손익</th>
          </tr>
        </thead>
        <tbody>
          {holdings.map((holding) => {
            const normalizedSymbol = holding.symbol.toUpperCase();
            const isFavorite = favoriteSymbols.has(normalizedSymbol);

            return (
              <tr key={holding.symbol}>
                <td>
                  <div className="stock-name-cell">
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
                            ? `${holding.symbol} 즐겨찾기 해제`
                            : `${holding.symbol} 즐겨찾기에 추가`
                        }
                        onClick={() => onToggleFavoriteSymbol?.(holding.symbol, holding.name)}
                      >
                        {isFavorite ? "★" : "☆"}
                      </button>
                    ) : (
                      <span className="order-symbol-star" aria-hidden="true">
                        ☆
                      </span>
                    )}
                    <span>{holding.name}</span>
                  </div>
                </td>
                <td>{holding.symbol}</td>
                <td>{formatNumber(holding.quantity)}</td>
                <td>{formatNumber(holding.avg_price)}</td>
                <td>{formatNumber(holding.current_price)}</td>
                <td className={holding.profit_loss >= 0 ? "positive" : "negative"}>
                  {formatNumber(holding.profit_loss)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
