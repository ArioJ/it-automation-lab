import json
import sys
from pathlib import Path

dry_run = "--apply" not in sys.argv
event = json.loads(Path("events/leaver.json").read_text())
data = json.loads(Path("mock_data/ad_users.json").read_text())
upn = event["user_principal_name"]
pending_path = Path("pending.json")

print("dry_run:", dry_run)
print("would disable:", upn)

user = next((item for item in data["users"] if item["user_principal_name"] == upn), None)

if user is None:
    print("not found")
elif dry_run:
    print("currently enabled:", user["enabled"])
    print("no changes written")
else:
    pending = {
        "action": "disable_user",
        "user_principal_name": upn,
        "status": "pending",
    }
    pending_path.write_text(json.dumps(pending, indent=2) + "\n")
    print("wrote pending.json")
    print("account still enabled:", user["enabled"])
