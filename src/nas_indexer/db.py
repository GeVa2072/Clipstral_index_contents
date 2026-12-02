from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb

TABLES = ("photos", "videos", "music")


class Database:
    def __init__(self, settings, schema_path="sql/schema.sql"):
        self.conn = psycopg.connect(settings.database_url, autocommit=True)
        register_vector(self.conn)
        if Path(schema_path).exists():
            with open(schema_path) as f:
                self.conn.execute(f.read())

    def is_indexed(self, table, path, size, mtime):
        cur = self.conn.execute(
            f"SELECT 1 FROM {table} WHERE path = %s AND size = %s AND mtime = %s LIMIT 1",
            (str(path), size, mtime),
        )
        return cur.fetchone() is not None

    def upsert(self, table, path, size, mtime, metadata, embedding):
        self.conn.execute(
            f"""INSERT INTO {table} (path, size, mtime, metadata, embedding)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (path) DO UPDATE SET
                    size = EXCLUDED.size,
                    mtime = EXCLUDED.mtime,
                    metadata = EXCLUDED.metadata,
                    embedding = EXCLUDED.embedding,
                    indexed_at = now()""",
            (str(path), size, mtime, Jsonb(metadata), embedding),
        )

    def search(self, table, embedding, limit):
        cur = self.conn.execute(
            f"""SELECT path, metadata, 1 - (embedding <=> %s) AS score
                FROM {table}
                ORDER BY embedding <=> %s
                LIMIT %s""",
            (embedding, embedding, limit),
        )
        return cur.fetchall()

    def find_duplicate_pairs(self, table, threshold):
        cur = self.conn.execute(
            f"""SELECT a.id, a.path, b.id, b.path, (a.embedding <=> b.embedding) AS dist
                FROM {table} a
                JOIN {table} b ON a.id < b.id
                WHERE a.embedding <=> b.embedding <= %s
                ORDER BY dist""",
            (1.0 - threshold,),
        )
        return cur.fetchall()

    def mark_duplicate(self, table, dup_id, keep_id):
        self.conn.execute(
            f"UPDATE {table} SET duplicate_of = %s WHERE id = %s AND duplicate_of IS NULL",
            (keep_id, dup_id),
        )

    def stats(self, table):
        cur = self.conn.execute(f"SELECT count(*), count(duplicate_of) FROM {table}")
        return cur.fetchone()
