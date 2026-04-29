import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import datetime, timezone

from db import init_db, get_db


def main():
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        result = conn.execute("DELETE FROM previews WHERE expires_at < ?", (now,))
        count = result.rowcount
    print(f"[clean_previews] Deleted {count} expired preview(s)")


if __name__ == "__main__":
    main()
