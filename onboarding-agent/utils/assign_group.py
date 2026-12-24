import json
import sys
from pathlib import Path

ALLOWED_GROUPS = ["IT-Support", "All-Employees"]
dry_run = "--apply" not in sys.argv
group_name = sys.argv[1]
event = json.loads(Path("events/joiner.json").read_text())
upn = event["user_principal_name"]
groups_path = Path("mock_data/ad_groups.json")
data = json.loads(groups_path.read_text())

print("dry_run:", dry_run)
print("user:", upn)
print("group:", group_name)

if group_name not in ALLOWED_GROUPS:
    print("denied: group not in ALLOWED_GROUPS")
else:
    group = next(item for item in data["groups"] if item["name"] == group_name)
    if upn in group["members"]:
        print("already a member, no changes written")
    elif dry_run:
        print("allowed")
        print("no changes written")
    else:
        group["members"].append(upn)
        groups_path.write_text(json.dumps(data, indent=2) + "\n")
        print("member added")
