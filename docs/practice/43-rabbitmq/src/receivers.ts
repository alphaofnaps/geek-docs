export const EXCHANGE = "shop.events";

// Nama penerima, dan kabar apa yang ia minta.
export const receivers: Record<string, string[]> = {
  warehouse: ["order.paid", "order.cancelled"],
  finance: ["order.paid", "order.cancelled"],
  email: ["order.*"],
  // support: ["order.shipped", "order.cancelled"],
};
