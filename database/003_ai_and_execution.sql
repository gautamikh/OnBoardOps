CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE onboarding_plans ADD COLUMN IF NOT EXISTS generation_mode text NOT NULL DEFAULT 'rules';
ALTER TABLE onboarding_plans ADD COLUMN IF NOT EXISTS sources jsonb NOT NULL DEFAULT '[]';
ALTER TABLE onboarding_plans ADD COLUMN IF NOT EXISTS model_name text;

CREATE TABLE IF NOT EXISTS policy_chunks (
    id text PRIMARY KEY,
    title text NOT NULL,
    content text NOT NULL,
    department text NOT NULL DEFAULT '*',
    location text NOT NULL DEFAULT '*',
    embedding_model text NOT NULL,
    embedding vector(768) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS demo_tickets (
    id uuid PRIMARY KEY,
    plan_id uuid NOT NULL REFERENCES onboarding_plans(id),
    task_index integer NOT NULL CHECK (task_index >= 0),
    title text NOT NULL,
    owner_team text NOT NULL,
    due_date date NOT NULL,
    status text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (plan_id, task_index)
);
