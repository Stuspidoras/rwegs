CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS jobs (
  job_id      UUID PRIMARY KEY,
  created_at  TIMESTAMP NOT NULL DEFAULT now(),
  status      TEXT NOT NULL,
  query       TEXT NOT NULL,
  params_json JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS documents (
  doc_id      TEXT PRIMARY KEY,
  job_id      UUID NOT NULL REFERENCES jobs(job_id),
  doc_type    TEXT NOT NULL,  -- post/comment
  owner_id    BIGINT,
  post_id     BIGINT,
  comment_id  BIGINT,
  vk_date_ts  BIGINT,
  text        TEXT NOT NULL,
  mongo_id    TEXT,
  created_at  TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_documents_job ON documents(job_id);

-- 5-class label:
-- very_negative / negative / neutral / positive / very_positive
CREATE TABLE IF NOT EXISTS sentiment (
  doc_id        TEXT PRIMARY KEY REFERENCES documents(doc_id),
  label         TEXT NOT NULL,
  confidence    REAL NOT NULL,
  model_version TEXT NOT NULL,
  created_at    TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS clusters (
  job_id          UUID NOT NULL REFERENCES jobs(job_id),
  cluster_id      INT NOT NULL,
  size            INT NOT NULL,
  label           TEXT,
  keyphrases_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  sentiment_dist  JSONB NOT NULL DEFAULT '{}'::jsonb,
  PRIMARY KEY (job_id, cluster_id)
);

CREATE TABLE IF NOT EXISTS doc_cluster (
  doc_id      TEXT PRIMARY KEY REFERENCES documents(doc_id),
  job_id      UUID NOT NULL REFERENCES jobs(job_id),
  cluster_id  INT,
  score       REAL,
  created_at  TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_doc_cluster_job ON doc_cluster(job_id);

CREATE TABLE IF NOT EXISTS reasons (
  doc_id      TEXT NOT NULL REFERENCES documents(doc_id),
  rank        INT NOT NULL,          -- 1..3
  reason_text TEXT NOT NULL,
  char_begin  INT,
  char_end    INT,
  score       REAL,
  PRIMARY KEY (doc_id, rank)
);
