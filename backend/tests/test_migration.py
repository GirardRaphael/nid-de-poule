import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def run_migration(database_path: Path) -> subprocess.CompletedProcess[str]:
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"
    return subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_fresh_database_is_created(tmp_path):
    database_path = tmp_path / "fresh.db"
    result = run_migration(database_path)
    assert result.returncode == 0, result.stderr

    connection = sqlite3.connect(database_path)
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    connection.close()
    assert {"potholes", "roads", "confirmations", "repairs", "agent_logs"} <= tables


def test_legacy_database_is_upgraded(tmp_path):
    database_path = tmp_path / "legacy.db"
    connection = sqlite3.connect(database_path)
    connection.executescript(
        """
        CREATE TABLE potholes (
            id INTEGER PRIMARY KEY,
            latitude FLOAT,
            longitude FLOAT,
            road_name VARCHAR,
            city VARCHAR,
            severity_label VARCHAR,
            severity_score INTEGER,
            status VARCHAR,
            created_at DATETIME
        );
        CREATE TABLE roads (
            id INTEGER PRIMARY KEY,
            road_name VARCHAR,
            city VARCHAR,
            pothole_count INTEGER,
            avg_severity FLOAT,
            damage_percentage FLOAT,
            traffic_level VARCHAR,
            repair_priority_score FLOAT,
            urgency_level VARCHAR,
            repair_quality_score FLOAT,
            total_repairs INTEGER,
            failed_repairs INTEGER,
            recurrence_rate FLOAT,
            avg_repair_lifespan_days FLOAT
        );
        CREATE TABLE confirmations (
            id INTEGER PRIMARY KEY,
            pothole_id INTEGER,
            user_id INTEGER,
            action VARCHAR,
            created_at DATETIME
        );
        INSERT INTO roads (id, road_name, city) VALUES (1, 'Main St', 'Montreal');
        INSERT INTO confirmations (id, pothole_id, user_id, action)
            VALUES (1, 1, NULL, 'confirm');
        """
    )
    connection.commit()
    connection.close()

    result = run_migration(database_path)
    assert result.returncode == 0, result.stderr

    connection = sqlite3.connect(database_path)
    road_columns = {row[1] for row in connection.execute("PRAGMA table_info(roads)")}
    confirmation_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(confirmations)")
    }
    pothole_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(potholes)")
    }
    legacy_user = connection.execute(
        "SELECT user_id FROM confirmations WHERE id=1"
    ).fetchone()[0]
    connection.close()

    assert {"road_name_key", "city_key"} <= road_columns
    assert "updated_at" in confirmation_columns
    assert "confidence_score" in pothole_columns
    assert legacy_user == "legacy-1"
