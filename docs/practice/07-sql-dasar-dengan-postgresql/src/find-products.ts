import pg from "pg";

type Product = { id: number; name: string; price: number };

const pool = new pg.Pool({
  connectionString: process.env.DATABASE_URL,
});

async function findProducts(category: string, maxPrice: number) {
  const result = await pool.query<Product>(
    `SELECT id, name, price
     FROM products
     WHERE category = $1 AND price <= $2
     ORDER BY price, id
     LIMIT 5`,
    [category, maxPrice],
  );
  return result.rows;
}

const category = process.argv[2] ?? "Pisau";
const maxPrice = Number(process.argv[3] ?? 50000);

try {
  const products = await findProducts(category, maxPrice);
  console.log(`${products.length} produk ditemukan`);
  for (const product of products) {
    console.log(`${product.id}. ${product.name}: Rp${product.price}`);
  }
} finally {
  await pool.end();
}
