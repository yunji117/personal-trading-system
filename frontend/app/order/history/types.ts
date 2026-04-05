export type OrderHistoryItem = {
  order_id: string;
  symbol: string;
  order_type: string;
  quantity: number;
  price: number;
  status: string;
  message: string;
  created_at: string;
};

export type OrderHistoryResponse = {
  orders: OrderHistoryItem[];
};
