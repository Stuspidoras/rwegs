CREATE TABLE IF NOT EXISTS vk_tokens (
  id               INT PRIMARY KEY DEFAULT 1,
  access_token     TEXT NOT NULL,
  refresh_token    TEXT NOT NULL,
  expires_at       TIMESTAMPTZ NOT NULL,
  scope            TEXT,
  token_type       TEXT,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_trigger WHERE tgname = 'vk_tokens_updated_at'
  ) THEN
    CREATE TRIGGER vk_tokens_updated_at
    BEFORE UPDATE ON vk_tokens
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
  END IF;
END $$;
