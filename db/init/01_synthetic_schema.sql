-- Synthetic banking/collections schema for LOCAL development only.
-- No organization data. Password below is a local placeholder; change it in .env/compose.

CREATE SCHEMA IF NOT EXISTS collections;

CREATE TABLE collections.customers (
    customer_id      BIGINT PRIMARY KEY,
    customer_segment TEXT NOT NULL,
    state_code       CHAR(2) NOT NULL,
    created_at       DATE NOT NULL
);

CREATE TABLE collections.accounts (
    account_id       BIGINT PRIMARY KEY,
    customer_id      BIGINT NOT NULL REFERENCES collections.customers(customer_id),
    product_type     TEXT NOT NULL,
    account_status   TEXT NOT NULL,  -- current, delinquent, charged_off, closed
    opened_at        DATE NOT NULL,
    current_balance  NUMERIC(14,2) NOT NULL,
    days_past_due    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE collections.payments (
    payment_id   BIGINT PRIMARY KEY,
    account_id   BIGINT NOT NULL REFERENCES collections.accounts(account_id),
    payment_date DATE NOT NULL,
    amount       NUMERIC(14,2) NOT NULL,
    channel      TEXT NOT NULL
);

INSERT INTO collections.customers VALUES
  (1,'retail','IL','2024-01-15'),(2,'retail','TX','2024-03-02'),(3,'small_business','IL','2023-11-20');
INSERT INTO collections.accounts VALUES
  (101,1,'credit_card','delinquent','2024-02-01',2450.00,45),
  (102,2,'credit_card','current','2024-04-10',820.50,0),
  (103,3,'loan','charged_off','2023-12-01',12500.00,180);
INSERT INTO collections.payments VALUES
  (1001,101,'2026-12-01',150.00,'online'),
  (1002,102,'2026-12-05',820.50,'mobile'),
  (1003,101,'2026-12-15',100.00,'phone');

-- Read-only application role: SELECT on approved schema only.
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_readonly') THEN
    CREATE ROLE app_readonly LOGIN PASSWORD 'change-me-local-only';
  END IF;
END $$;
REVOKE ALL ON SCHEMA collections FROM PUBLIC;
GRANT USAGE ON SCHEMA collections TO app_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA collections TO app_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA collections GRANT SELECT ON TABLES TO app_readonly;
