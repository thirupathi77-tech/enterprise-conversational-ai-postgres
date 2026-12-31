-- Prisma Postgres SOURCE database setup. Synthetic data only.
-- Prisma does not support custom roles, so no CREATE ROLE / GRANT here.
-- Read-only protection is enforced in the application (validator + read-only txn).
CREATE SCHEMA IF NOT EXISTS collections;
CREATE TABLE IF NOT EXISTS collections.customers (
    customer_id BIGINT PRIMARY KEY, customer_segment TEXT NOT NULL,
    state_code CHAR(2) NOT NULL, created_at DATE NOT NULL);
CREATE TABLE IF NOT EXISTS collections.accounts (
    account_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES collections.customers(customer_id),
    product_type TEXT NOT NULL, account_status TEXT NOT NULL,
    opened_at DATE NOT NULL, current_balance NUMERIC(14,2) NOT NULL,
    days_past_due INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS collections.payments (
    payment_id BIGINT PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES collections.accounts(account_id),
    payment_date DATE NOT NULL, amount NUMERIC(14,2) NOT NULL, channel TEXT NOT NULL);
INSERT INTO collections.customers VALUES
 (1,'retail','IL','2024-01-15'),(2,'retail','TX','2024-03-02'),(3,'small_business','IL','2023-11-20')
ON CONFLICT (customer_id) DO NOTHING;
INSERT INTO collections.accounts VALUES
 (101,1,'credit_card','delinquent','2024-02-01',2450.00,45),
 (102,2,'credit_card','current','2024-04-10',820.50,0),
 (103,3,'loan','charged_off','2023-12-01',12500.00,180)
ON CONFLICT (account_id) DO NOTHING;
INSERT INTO collections.payments VALUES
 (1001,101,'2026-12-01',150.00,'online'),(1002,102,'2026-12-05',820.50,'mobile'),
 (1003,101,'2026-12-15',100.00,'phone')
ON CONFLICT (payment_id) DO NOTHING;
