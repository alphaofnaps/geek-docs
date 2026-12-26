-- Pembayaran yang ada di penyedia, tetapi tidak ada di database.
SET timezone = 'Asia/Jakarta';
CREATE TEMP TABLE provider (
  provider_ref text PRIMARY KEY,
  amount       integer NOT NULL,
  paid_at      timestamptz NOT NULL
);
\copy provider FROM '/backups/provider-payments.csv' CSV HEADER

SELECT coalesce(v.paid_at::date::text, 'total') AS day,
       count(*)      AS payments,
       sum(v.amount) AS amount
FROM provider v
LEFT JOIN payments p USING (provider_ref)
WHERE p.id IS NULL
GROUP BY ROLLUP (v.paid_at::date)
ORDER BY v.paid_at::date;

SELECT date_trunc('minute', max(v.paid_at)
         - (SELECT max(created_at) FROM orders)) AS lost_time
FROM provider v;
