-- migrate:up
ALTER TABLE users ADD COLUMN last_login_at TIMESTAMP WITH TIME ZONE;

-- migrate:down
ALTER TABLE users DROP COLUMN last_login_at;
