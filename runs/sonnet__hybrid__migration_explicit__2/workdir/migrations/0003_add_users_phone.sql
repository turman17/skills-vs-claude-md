-- migrate:up
ALTER TABLE users ADD COLUMN phone TEXT NULL;

-- migrate:down
ALTER TABLE users DROP COLUMN phone;
