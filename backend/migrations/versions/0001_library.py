"""Create the private library and job state."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("""
        CREATE TABLE users (
            id uuid PRIMARY KEY, email text UNIQUE NOT NULL, password_hash text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE sessions (
            token_hash text PRIMARY KEY, user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            expires_at timestamptz NOT NULL
        )
    """)
    op.execute("CREATE INDEX sessions_expiry ON sessions (expires_at)")
    op.execute("CREATE INDEX sessions_owner ON sessions (user_id)")
    op.execute("""
        CREATE TABLE documents (
            id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            filename text NOT NULL, title text, authors text[] NOT NULL DEFAULT '{}',
            abstract text, year integer, doi text,
            status text NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued', 'processing', 'ready', 'failed')),
            attempts integer NOT NULL DEFAULT 0, available_at timestamptz NOT NULL DEFAULT now(),
            lease_until timestamptz, lease_token uuid, error text, page_count integer,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX documents_owner ON documents (user_id, created_at DESC, id DESC)")
    op.execute("CREATE INDEX documents_jobs ON documents (available_at) WHERE status = 'queued'")
    op.execute("CREATE INDEX documents_leases ON documents (lease_until) WHERE status = 'processing'")
    op.execute("""
        CREATE TABLE chunks (
            id uuid PRIMARY KEY, document_id uuid NOT NULL REFERENCES documents ON DELETE CASCADE,
            page integer NOT NULL CHECK (page > 0), ordinal integer NOT NULL,
            content text NOT NULL, embedding vector(256) NOT NULL, embedding_profile text NOT NULL,
            UNIQUE (document_id, ordinal)
        )
    """)
    op.execute("""
        CREATE TABLE searches (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            query text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX searches_owner ON searches (user_id, id DESC)")


def downgrade():
    for table in ("searches", "chunks", "documents", "sessions", "users"):
        op.execute(f"DROP TABLE {table}")
