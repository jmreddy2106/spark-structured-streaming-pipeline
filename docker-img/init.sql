CREATE TABLE IF NOT EXISTS issues (
  id BIGINT NOT NULL,
  title TEXT,
  program_name VARCHAR(250) NOT NULL,
  PRIMARY KEY (id, program_name)
);
