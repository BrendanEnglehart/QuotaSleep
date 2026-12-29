"""Test Cases"""
import sqlite3
from pathlib import Path
from unittest.mock import patch
import pytest

from qsleep.quotesleep import Qsleep


@pytest.fixture
def repo_path(tmp_path: Path) -> str:
    """Return a temporary SQLite repo prefix (without .db, matching Qsleep.db)."""
    return str(tmp_path / "test_repo")


def read_logged_values(db_file: Path) -> list[float]:
    with sqlite3.connect(db_file) as conn:
        rows = conn.execute("SELECT value FROM sleep_times ORDER BY rowid").fetchall()
    return [r[0] for r in rows]


def test_normal_sleep_logs_target_not_minimum(repo_path: str):
    """Under 75% of cap, should sleep `target` and record `target` (not `minimum`)."""
    qs = Qsleep(target=5.0, cap=100.0, minimum=1.0, repo=repo_path, timeframe=3600.0)

    with patch("qsleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(5.0)
    logged = read_logged_values(Path(f"{repo_path}.db"))
    assert logged == [5.0]


def test_falloff_zone_between_75_and_100_percent(repo_path: str):
    """Once cumulative sleep + target exceeds 75% of cap, fall off toward minimum."""
    qs = Qsleep(target=10.0, cap=100.0, minimum=1.0, repo=repo_path, timeframe=3600.0)
    db_file = Path(f"{repo_path}.db")

    # Seed 70s of prior sleep so 70 + 10 = 80 > 75 (75% of 100)
    with sqlite3.connect(db_file) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sleep_times (value REAL, date INTEGER DEFAULT (unixepoch()))")
        conn.execute("INSERT INTO sleep_times (value, date) VALUES (?, unixepoch())", (70.0,))

    with patch("qsleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    # Remaining headroom is 30; 10 * (30 / 100) = 3.0 >= min(1.0)
    mock_sleep.assert_called_once_with(pytest.approx(3.0))
    logged = read_logged_values(db_file)
    assert logged[-1] == pytest.approx(3.0)


def test_falloff_clamps_to_minimum(repo_path: str):
    """Falloff calculation should never go below `minimum`."""
    qs = Qsleep(target=10.0, cap=100.0, minimum=4.0, repo=repo_path, timeframe=3600.0)
    db_file = Path(f"{repo_path}.db")

    with sqlite3.connect(db_file) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sleep_times (value REAL, date INTEGER DEFAULT (unixepoch()))")
        conn.execute("INSERT INTO sleep_times (value, date) VALUES (?, unixepoch())", (98.0,))

    with patch("qsleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(4.0)
    assert read_logged_values(db_file)[-1] == 4.0


def test_over_cap_sleeps_minimum_and_logs_it(repo_path: str):
    """When cumulative sleep exceeds `cap`, sleep `minimum` (if > 0) and record it."""
    qs = Qsleep(target=10.0, cap=100.0, minimum=2.0, repo=repo_path, timeframe=3600.0)
    db_file = Path(f"{repo_path}.db")

    with sqlite3.connect(db_file) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sleep_times (value REAL, date INTEGER DEFAULT (unixepoch()))")
        conn.execute("INSERT INTO sleep_times (value, date) VALUES (?, unixepoch())", (120.0,))

    with patch("qsleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(2.0)
    assert read_logged_values(db_file)[-1] == 2.0


def test_timeframe_excludes_expired_entries(repo_path: str):
    """Entries older than `timeframe` seconds should not count toward quota."""
    qs = Qsleep(target=5.0, cap=10.0, minimum=0.5, repo=repo_path, timeframe=60.0)
    db_file = Path(f"{repo_path}.db")

    with sqlite3.connect(db_file) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sleep_times (value REAL, date INTEGER DEFAULT (unixepoch()))")
        # 2 hours ago -> outside 60s timeframe
        conn.execute("INSERT INTO sleep_times (value, date) VALUES (?, unixepoch() - 7200)", (500.0,))

    with patch("qsleep.quotesleep.sleep") as mock_sleep:
        qs.sleep()

    mock_sleep.assert_called_once_with(5.0)


def test_kwargs_override_in_sleep(repo_path: str):
    """Calling qs.sleep(target=..., cap=...) should override defaults for that call."""
    qs = Qsleep(target=20.0, cap=500.0, minimum=1.0, repo=repo_path, timeframe=3600.0)

    with patch("qsleep.quotesleep.sleep") as mock_sleep:
        qs.sleep(target=2.0, cap=50.0)

    mock_sleep.assert_called_once_with(2.0)


def test_auto_generated_repo_name_is_string_and_consistent():
    """Default repo generation should return a deterministic hex digest string."""
    def helper():
        return Qsleep(repo="").default_repo

    r1 = helper()
    r2 = helper()
    assert isinstance(r1, str) and len(r1) == 32
    assert r1 == r2