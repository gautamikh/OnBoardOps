ALTER TABLE policy_chunks ADD COLUMN IF NOT EXISTS owner_team text;
ALTER TABLE policy_chunks ADD COLUMN IF NOT EXISTS days_from_start integer;
