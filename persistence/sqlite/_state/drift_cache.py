"""The schema drift check of a reader, skipped while the store's schema is the one last found complete."""

import sqlite3
from pathlib import Path
from typing import Callable, Optional

# Stores whose last check was clean: file identity and ``PRAGMA schema_version`` at that time.
_DRIFT_FREE_STORES: dict[Path, tuple[tuple[int, int], int]] = {}


def drift_unless_checked(
    db_path: Path, conn: sqlite3.Connection, identity: Optional[tuple[int, int]],
    check: Callable[[sqlite3.Connection], Optional[str]],
) -> Optional[str]:
    """``check(conn)``, or None when this file's schema already passed it. *identity*: the file's, read before
    *conn* opened it. A restore into the same file is seen too: SQLite's backup raises ``schema_version`` (only a
    version set by hand could hide it)."""
    if identity is None:
        return check(conn)
    # Read before the check, so a schema change during it is checked again on the next open.
    seen = (identity, conn.execute("PRAGMA schema_version").fetchone()[0])
    if _DRIFT_FREE_STORES.get(db_path) == seen:
        return None
    drift = check(conn)
    if drift is None:
        _DRIFT_FREE_STORES[db_path] = seen
    return drift
