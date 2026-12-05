"""Store chunk embeddings as half-precision vectors.

float16 halves the embedding column and its HNSW index (about 200 MB on the
full corpus), which keeps the database inside Supabase's free-plan 500 MB and
makes each index page cover twice as many vectors. Retrieval quality is
unchanged on the golden set (see evals/results/retrieval.md).

Revision ID: 0005_halfvec_embeddings
Revises: 0004_structured_document_tables
"""

from alembic import op

revision = "0005_halfvec_embeddings"
down_revision = "0004_structured_document_tables"
branch_labels = None
depends_on = None

INDEX = "ix_document_chunks_embedding_hnsw"


def _allow_long_index_build() -> None:
    # Supabase caps statements at 2 minutes; rebuilding HNSW over the full corpus
    # takes longer on the free tier. SET LOCAL scopes both to this migration.
    op.execute("SET LOCAL statement_timeout = 0")
    op.execute("SET LOCAL maintenance_work_mem = '64MB'")


def upgrade() -> None:
    _allow_long_index_build()
    op.execute(f"DROP INDEX IF EXISTS {INDEX}")
    op.execute(
        "ALTER TABLE document_chunks "
        "ALTER COLUMN embedding TYPE halfvec(1536) USING embedding::halfvec(1536)"
    )
    op.execute(f"CREATE INDEX {INDEX} ON document_chunks USING hnsw (embedding halfvec_cosine_ops)")


def downgrade() -> None:
    _allow_long_index_build()
    op.execute(f"DROP INDEX IF EXISTS {INDEX}")
    op.execute(
        "ALTER TABLE document_chunks "
        "ALTER COLUMN embedding TYPE vector(1536) USING embedding::vector(1536)"
    )
    op.execute(f"CREATE INDEX {INDEX} ON document_chunks USING hnsw (embedding vector_cosine_ops)")
