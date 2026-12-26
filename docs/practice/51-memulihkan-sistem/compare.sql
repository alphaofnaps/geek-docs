-- Mencocokkan database dengan daftar dari penyedia pembayaran.
SET timezone = 'Asia/Jakarta';
CREATE TEMP TABLE provider (
  provider_ref text PRIMARY KEY,
  amount       integer NOT NULL,
  paid_at      timestamptz NOT NULL
);
\copy provider FROM '/backups/provider-payments.csv' CSV HEADER

SELECT
  count(*)                                AS provider,
  count(*) FILTER (WHERE p.id IS NULL)    AS missing,
  count(*) FILTER (WHERE p.amount <> v.amount) AS different
FROM provider v
LEFT JOIN payments p USING (provider_ref)
WHERE v.paid_at < timestamptz :'at';
