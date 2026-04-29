import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import shutil
import httpx

from config import NIM_API_KEY, NIM_BASE_URL, SMTP_USER, SMTP_PASSWORD
from services.notifications import send_email

ADMIN_EMAIL = SMTP_USER


def main():
    issues = []

    if NIM_API_KEY:
        try:
            resp = httpx.get(f"{NIM_BASE_URL}/models", headers={"Authorization": f"Bearer {NIM_API_KEY}"}, timeout=10)
            if resp.status_code >= 400:
                issues.append(f"NIM API returned {resp.status_code}")
        except Exception as e:
            issues.append(f"NIM API unreachable: {e}")

    disk = shutil.disk_usage("/")
    free_gb = disk.free / (1024**3)
    if free_gb < 1:
        issues.append(f"Low disk space: {free_gb:.1f}GB free")

    try:
        resp = httpx.get("http://localhost:8000/health", timeout=5)
        if resp.status_code != 200:
            issues.append(f"FastAPI health check returned {resp.status_code}")
    except Exception:
        issues.append("FastAPI server is not responding on localhost:8000")

    if issues:
        body = "<h2>AgentDesk Health Alert</h2><ul>" + "".join(f"<li>{i}</li>" for i in issues) + "</ul>"
        if ADMIN_EMAIL:
            try:
                send_email(ADMIN_EMAIL, "AgentDesk Health Alert", body)
            except Exception:
                pass
        for issue in issues:
            print(f"[health_check] ISSUE: {issue}")
    else:
        print("[health_check] All systems OK")


if __name__ == "__main__":
    main()
