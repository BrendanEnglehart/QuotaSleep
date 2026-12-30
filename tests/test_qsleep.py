"""Test Cases"""

import sqlite3
from pathlib import Path
from unittest.mock import patch
import pytest

from quotasleep import Qsleep


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """Return a temporary SQLite database file path."""
    return tmp_path / "test_filename.db"


def seed_sleep_rows(db_file: Path, table: str, rows: list[tuple[float, str]]) -> None:
    """Create the repo table and seed (value, sql_offset_expr) entries."""
    with sqlite3.connect(db_file) as conn:
        conn.execute(
            f"CREATE TABLE IF NOT EXISTS {table} ("
            "value REAL, "
            "date INTEGER DEFAULT (unixepoch())"
            ")"
        )
        for value, offset_expr in rows:
            conn.execute(
                f"INSERT INTO {table} (value, date) VALUES (?, {offset_expr})",
                (value,),
            )
        conn.commit()


def read_logged_values(db_file: Path, table: str) -> list[float]:
    with sqlite3.connect(db_file) as conn:
        rows = conn.execute(f"SELECT value FROM {table} ORDER BY rowid").fetchall()
    return [r[0] for r in rows]


def test_normal_sleep_logs_target_not_minimum(db_path: Path):
    """Under gradient threshold, should sleep `target` and record `target`."""
    qs = Qsleep(
        target=5.0,
        cap=100.0,
        minimum=1.0,
        filename=str(db_path),
        repo="test_sleep",
        timeframe=3600.0,
    )

    with patch("quotasleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(5.0)
    assert read_logged_values(db_path, "test_sleep") == [5.0]


def test_falloff_zone_between_gradient_and_cap(db_path: Path):
    """Once cumulative sleep + target exceeds gradient * cap, fall off toward minimum."""
    qs = Qsleep(
        target=10.0,
        cap=100.0,
        minimum=1.0,
        filename=str(db_path),
        repo="test_sleep",
        timeframe=3600.0,
        gradient=0.75,
        num_digits=2,
    )
    seed_sleep_rows(db_path, "test_sleep", [(70.0, "unixepoch()")])

    with patch("quotasleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    # 10 * ((100 - 70) / 100) = 3.0 >= minimum (1.0)
    mock_sleep.assert_called_once_with(pytest.approx(3.0))
    assert read_logged_values(db_path, "test_sleep")[-1] == pytest.approx(3.0)


def test_falloff_clamps_to_minimum(db_path: Path):
    """Falloff calculation should never go below `minimum`."""
    qs = Qsleep(
        target=10.0,
        cap=100.0,
        minimum=4.0,
        filename=str(db_path),
        repo="test_sleep",
        timeframe=3600.0,
    )
    seed_sleep_rows(db_path, "test_sleep", [(98.0, "unixepoch()")])

    with patch("quotasleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(4.0)
    assert read_logged_values(db_path, "test_sleep")[-1] == 4.0


def test_over_cap_sleeps_minimum_and_logs_it(db_path: Path):
    """When cumulative sleep exceeds `cap`, sleep `minimum` (if > 0) and record it."""
    qs = Qsleep(
        target=10.0,
        cap=100.0,
        minimum=2.0,
        filename=str(db_path),
        repo="test_sleep",
        timeframe=3600.0,
    )
    seed_sleep_rows(db_path, "test_sleep", [(120.0, "unixepoch()")])

    with patch("quotasleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(2.0)
    assert read_logged_values(db_path, "test_sleep")[-1] == 2.0


def test_timeframe_excludes_expired_entries(db_path: Path):
    """Entries older than `timeframe` seconds should not count toward quota."""
    qs = Qsleep(
        target=5.0,
        cap=10.0,
        minimum=0.5,
        filename=str(db_path),
        repo="test_sleep",
        timeframe=60.0,
    )
    seed_sleep_rows(db_path, "test_sleep", [(500.0, "unixepoch() - 7200")])

    with patch("quotasleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(5.0)


def test_kwargs_override_in_sleep(db_path: Path):
    """Calling qs.sleep(target=..., cap=...) should override defaults for that call."""
    qs = Qsleep(
        target=20.0,
        cap=500.0,
        minimum=1.0,
        filename=str(db_path),
        repo="test_sleep",
        timeframe=3600.0,
    )

    with patch("quotasleep.quotesleep.sleep") as mock_sleep:
        qs.sleep(target=2.0, cap=50.0)

    mock_sleep.assert_called_once_with(2.0)


def test_auto_generated_repo_name_is_string_and_consistent():
    """Default repo generation should return a deterministic MD5 hex digest."""

    def helper():
        return Qsleep(repo="").default_repo

    r1 = helper()
    r2 = helper()
    assert isinstance(r1, str) and len(r1) == 32
    assert r1 == r2