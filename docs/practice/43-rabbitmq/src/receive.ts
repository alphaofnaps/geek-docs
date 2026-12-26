// Penerima: node src/receive.ts email
import { writeFileSync } from "node:fs";
import amqp from "amqplib";
import { EXCHANGE, receivers } from "./receivers.ts";

const name = process.argv[2] ?? "";
const keys = receivers[name];
if (!keys) {
  console.error(`${name} belum terdaftar di receivers.ts`);
  process.exit(1);
}

const queue = `${name}.orders`;
const connection = await amqp.connect(process.env.AMQP_URL!);
const channel = await connection.createChannel();
await channel.assertExchange(EXCHANGE, "topic", { durable: true });
await channel.assertQueue(queue, {
  durable: true,
  arguments: { "x-queue-type": "quorum" },
});
for (const key of keys) {
  await channel.bindQueue(queue, EXCHANGE, key);
}

await channel.prefetch(1);
await channel.consume(queue, (delivery) => {
  if (!delivery) return;
  const message = JSON.parse(delivery.content.toString());
  console.log(`terima ${delivery.fields.routingKey} ` +
    `pesanan ${message.orderId}`);
  channel.ack(delivery); // selesai, hapus dari queue
});
console.log(`menunggu kabar: ${keys.join(", ")}`);
writeFileSync("/tmp/ready", ""); // tanda siap untuk Docker

process.on("SIGTERM", async () => {
  await connection.close();
  process.exit(0);
});
