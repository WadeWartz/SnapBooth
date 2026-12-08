import importlib

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text


def test_session_revision_migration_preserves_existing_users(monkeypatch):
    migration = importlib.import_module(
        "migrations.versions.005_admin_session_revision"
    )
    engine = create_engine("sqlite:///:memory:")

    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE users ("
                "id VARCHAR(36) PRIMARY KEY, email VARCHAR(255) NOT NULL)"
            )
        )
        connection.execute(
            text("INSERT INTO users (id, email) VALUES ('existing', 'old@example.com')")
        )
        operations = Operations(MigrationContext.configure(connection))
        monkeypatch.setattr(migration, "op", operations)

        migration.upgrade()

        columns = {column["name"] for column in inspect(connection).get_columns("users")}
        assert "session_revision" in columns
        assert connection.scalar(
            text("SELECT session_revision FROM users WHERE id = 'existing'")
        ) == 0

        connection.execute(
            text("INSERT INTO users (id, email) VALUES ('new', 'new@example.com')")
        )
        assert connection.scalar(
            text("SELECT session_revision FROM users WHERE id = 'new'")
        ) == 0

        migration.downgrade()

        columns_after_downgrade = {
            column["name"] for column in inspect(connection).get_columns("users")
        }
        assert "session_revision" not in columns_after_downgrade
        assert connection.scalar(
            text("SELECT COUNT(*) FROM users")
        ) == 2
