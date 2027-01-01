-- Run as DBA on org PostgreSQL. Password from vault, never commit real secret.
-- CREATE ROLE app_readonly LOGIN PASSWORD 'CHANGE_ME_FROM_VAULT';
ALTER ROLE app_readonly SET default_transaction_read_only = on;
ALTER ROLE app_readonly SET statement_timeout = '20s';
ALTER ROLE app_readonly SET lock_timeout = '2s';
REVOKE ALL ON SCHEMA public FROM app_readonly;
GRANT USAGE ON SCHEMA collections TO app_readonly;
GRANT SELECT ON collections.customers, collections.accounts, collections.payments TO app_readonly;
