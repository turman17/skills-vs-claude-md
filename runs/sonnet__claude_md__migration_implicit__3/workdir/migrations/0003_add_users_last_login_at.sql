-- migrate:up
ALTER TABLE users ADD COLUMN last_login_at TIMESTAMP NULL;

-- migrate:down
ALTER TABLE users DROP COLUMN last_login_at;
