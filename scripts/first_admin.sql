-- psql -v email=verified@example.org -f scripts/first_admin.sql
\set ON_ERROR_STOP on
BEGIN;
SELECT pg_advisory_xact_lock(99001);
WITH promoted AS (
    UPDATE users SET role='ADMIN'
    WHERE email=:'email' AND is_verified AND NOT blocked AND role='CUSTOMER'
      AND NOT EXISTS (SELECT FROM users WHERE role='ADMIN' AND NOT blocked AND is_verified)
    RETURNING id
)
INSERT INTO audit(author, target, change, reason)
SELECT id, 'user/' || id, '{"role":["CUSTOMER","ADMIN"]}', 'first verified administrator'
FROM promoted RETURNING author;
COMMIT;
