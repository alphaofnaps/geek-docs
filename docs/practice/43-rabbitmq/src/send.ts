// Pengirim: node src/send.ts paid 6000301
import amqp from "amqplib";
import { EXCHANGE } from "./receivers.ts";

const totals: Record<string, number> = {
  "6000301": 240000, // Hendra: 2 Panci 20 cm
  "6000302": 85000,  // Tika: 1 Wajan 28 cm
  "6000303": 150000, // Wulan: 1 Set pisau dapur
};
const types: Record<string, string> = {
  paid: "OrderPaid",
  shipped: "OrderShipped",
  cancelled: "OrderCancelled",
};

const [word = "", orderId = ""] = process.argv.slice(2);
if (!types[word] || !totals[orderId]) {
  console.error("Pakai: paid|shipped|cancelled 6000301|6000302|6000303");
  process.exit(1);
}
const message = {
  id: crypto.randomUUID(),
  version: 1,
  type: types[word],
  orderId: Number(orderId),
  total: totals[orderId],
};

const connection = await amqp.connect(process.env.AMQP_URL!);
const channel = await connection.createConfirmChannel();
await channel.assertExchange(EXCHANGE, "topic", { durable: true });
channel.publish(EXCHANGE, `order.${word}`,
  Buffer.from(JSON.stringify(message)), { persistent: true });
await channel.waitForConfirms(); // RabbitMQ sudah menyimpannya
console.log(`terkirim: order.${word} pesanan ${orderId}`);
await connection.close();
