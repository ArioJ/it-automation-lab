import json
import sys
from pathlib import Path

dry_run = "--apply" not in sys.argv
event = json.loads(Path("events/joiner.json").read_text())
ad_path = Path("mock_data/ad_users.json")
data = json.loads(ad_path.read_text())
upn = event["user_principal_name"]

already_exists = any(user["user_principal_name"] == upn for user in data["users"])

print("dry_run:", dry_run)
print("user:", upn)

if already_exists:
    print("already exists, no changes written")
elif dry_run:
    print("no changes written")
else:
    data["users"].append(
        {
            "employee_id": event["employee_id"],
            "display_name": event["display_name"],
            "user_principal_name": upn,
            "department": event["department"],
            "enabled": True,
        }
    )
    ad_path.write_text(json.dumps(data, indent=2) + "\n")
    print("user created")
