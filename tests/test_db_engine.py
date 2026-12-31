from app.db.engine import normalize_database_url


def test_normalize_prisma_url():
    assert normalize_database_url("postgres://u:p@pooled.db.prisma.io:5432/postgres?sslmode=require") == \
        "postgresql+psycopg://u:p@pooled.db.prisma.io:5432/postgres?sslmode=require"


def test_normalize_plain_postgresql_url():
    assert normalize_database_url("postgresql://u:p@host/db").startswith("postgresql+psycopg://")


def test_keep_sqlalchemy_url():
    url = "postgresql+psycopg://u:p@host/db"
    assert normalize_database_url(url) == url
