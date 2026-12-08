-- migrate:up
CREATE TABLE users (
    id BIGINT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE
);

-- migrate:down
DROP TABLE users;
