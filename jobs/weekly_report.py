import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import datetime, timedelta, timezone

from db import init_db, get_all_active_clients, get_weekly_stats
from services.notifications import send_weekly_report


def main():
    init_db()
    today = datetime.now(timezone.utc)
    end_date = (today - timedelta(days=1)).strftime("%Y-%m-%d")
    start_date = (today - timedelta(days=7)).strftime("%Y-%m-%d")
    clients = get_all_active_clients()

    for client in clients:
        stats, top_questions = get_weekly_stats(client["id"], start_date, end_date)
        if stats["conversations"] == 0:
            continue
        try:
            send_weekly_report(client["owner_email"], client["business_name"], stats, top_questions)
            print(f"[weekly_report] Sent to {client['owner_email']}")
        except Exception as e:
            print(f"[weekly_report] Failed for {client['id']}: {e}")


if __name__ == "__main__":
    main()
