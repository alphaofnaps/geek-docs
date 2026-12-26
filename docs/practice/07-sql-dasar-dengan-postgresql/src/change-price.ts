import pg from "pg";

type Product = { id: number; name: string; price: number };

const pool = new pg.Pool({
  connectionString: process.env.DATABASE_URL,
});

async function changePrice(id: number, price: number) {
  const result = await pool.query<Product>(
    `UPDATE products SET price = $1
     WHERE id = $2
     RETURNING id, name, price`,
    [price, id],
  );
  return result.rows[0];
}

const id = Number(process.argv[2]);
const price = Number(process.argv[3]);

try {
  if (!Number.isInteger(id) || !Number.isInteger(price) || price <= 0) {
    throw new Error("Tulis ID produk dan harga baru, misalnya: 1 90000");
  }
  const product = await changePrice(id, price);
  console.log(
    product
      ? `Harga ${product.name} sekarang Rp${product.price}`
      : `Produk ${id} tidak ditemukan`,
  );
} catch (error) {
  console.error("Gagal:", error instanceof Error ? error.message : error);
  process.exitCode = 1;
} finally {
  await pool.end();
}
