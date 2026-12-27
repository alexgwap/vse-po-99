\set ON_ERROR_STOP on
\getenv runtime_user VSE_PO_99_RUNTIME_USER
\getenv runtime_password VSE_PO_99_RUNTIME_PASSWORD
\if :{?runtime_user}
\else
  \set runtime_user vse_po_99
\endif
BEGIN;
SELECT set_config('app.runtime_user', :'runtime_user', true);
DO $$
DECLARE
  runtime_user text := current_setting('app.runtime_user');
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = runtime_user) THEN
    EXECUTE format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION', runtime_user);
  ELSIF EXISTS (SELECT FROM pg_roles WHERE rolname = runtime_user
         AND (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls)) THEN
    RAISE EXCEPTION 'Unsafe existing runtime role %. Use an isolated cluster.', runtime_user;
  END IF;
END $$;
ALTER ROLE :"runtime_user" PASSWORD :'runtime_password';
GRANT USAGE ON SCHEMA public TO :"runtime_user";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO :"runtime_user";
GRANT SELECT, INSERT, UPDATE ON users, products, content, restaurant, orders, outbox TO :"runtime_user";
GRANT SELECT, INSERT, UPDATE, DELETE ON parts, membership, basket, addresses, order_items TO :"runtime_user";
GRANT SELECT, INSERT ON history, audit TO :"runtime_user";
COMMIT;
