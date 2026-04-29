import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import datetime, timedelta, timezone

from db import init_db, get_all_active_clients, get_daily_stats
from services.notifications import send_daily_digest


def main():
    init_db()
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    clients = get_all_active_clients()

    for client in clients:
        stats = get_daily_stats(client["id"], yesterday)
        if stats["conversations"] == 0:
            continue
        try:
            send_daily_digest(client["owner_email"], client["business_name"], stats)
            print(f"[daily_digest] Sent to {client['owner_email']}")
        except Exception as e:
            print(f"[daily_digest] Failed for {client['id']}: {e}")


if __name__ == "__main__":
    main()
