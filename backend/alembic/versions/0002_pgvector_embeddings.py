"""Enable pgvector extension and create knowledge_embeddings table with HNSW index.

Revision ID: 0002_pgvector_embeddings
Revises: 0001_initial_schema
Create Date: 2026-12-30

Safe across dialects: creates pgvector extension, vector column, and HNSW index on
PostgreSQL; creates a JSON-compatible table on SQLite for unit tests. Never drops
production data tables on upgrade.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_pgvector_embeddings"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS knowledge_embeddings (
                id SERIAL PRIMARY KEY,
                knowledge_document_id INTEGER NOT NULL
                    REFERENCES knowledge_documents(id) ON DELETE CASCADE,
                chunk_index INTEGER NOT NULL DEFAULT 0,
                chunk_text TEXT NOT NULL,
                embedding_model VARCHAR(128) NOT NULL DEFAULT 'amazon.titan-embed-text-v2:0',
                embedding vector(1024) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                CONSTRAINT uq_knowledge_embeddings_doc_chunk UNIQUE (knowledge_document_id, chunk_index)
            )
            """
        )
        op.execute(
            """
            CREATE INDEX IF NOT EXISTS ix_knowledge_embeddings_hnsw_cosine
            ON knowledge_embeddings
            USING hnsw (embedding vector_cosine_ops)
            WITH (m = 16, ef_construction = 64)
            """
        )
    else:
        op.create_table(
            "knowledge_embeddings",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "knowledge_document_id",
                sa.Integer(),
                sa.ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("chunk_text", sa.Text(), nullable=False),
            sa.Column("embedding_model", sa.String(128), nullable=False, server_default="tfidf"),
            sa.Column("embedding_json", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint("knowledge_document_id", "chunk_index", name="uq_knowledge_embeddings_doc_chunk"),
        )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS knowledge_embeddings")
