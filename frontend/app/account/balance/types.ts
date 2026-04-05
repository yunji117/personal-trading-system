export type Holding = {
  symbol: string;
  name: string;
  quantity: number;
  avg_price: number;
  current_price: number;
  profit_loss: number;
};

export type AccountBalanceResponse = {
  total_asset: number;
  cash: number;
  profit_loss: number;
  holdings: Holding[];
};
