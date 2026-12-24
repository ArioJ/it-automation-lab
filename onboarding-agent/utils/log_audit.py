from datetime import datetime, timezone
from pathlib import Path

def log_audit(action, target, result):
    line = f"{datetime.now(timezone.utc).isoformat()} action={action} target={target} result={result}\n"
    Path("audit.log").open("a").write(line)
    print("audit logged:", action, target, result)

if __name__ == "__main__":
    log_audit("approve_disable_user", "ada.lovelace@contoso.com", "approved")
