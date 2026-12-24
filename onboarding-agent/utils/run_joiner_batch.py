import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.graph_readonly import find_user_by_upn
from utils.lab import assign_group, create_user

batch_path = Path("events/joiners_batch.json")
dry_run = True
for arg in sys.argv[1:]:
    if arg == "--apply":
        dry_run = False
    elif not arg.startswith("-"):
        batch_path = Path(arg)

batch = json.loads(batch_path.read_text())
results = []

for user in batch["users"]:
    upn = user["user_principal_name"]
    created = create_user(
        user_principal_name=upn,
        display_name=user["display_name"],
        employee_id=user["employee_id"],
        department=user["department"],
        dry_run=dry_run,
    )

    if not dry_run and created.get("ok") and created.get("changed"):
        for _ in range(8):
            if find_user_by_upn(upn) is not None:
                break
            time.sleep(2)

    group_results = []
    for group_name in user.get("groups", []):
        if dry_run and created.get("ok"):
            group_results.append(
                {
                    "ok": True,
                    "backend": "graph",
                    "dry_run": True,
                    "changed": False,
                    "message": "would add member after user create, no changes written",
                    "user_principal_name": upn,
                    "group_name": group_name,
                }
            )
        else:
            group_results.append(
                assign_group(
                    user_principal_name=upn,
                    group_name=group_name,
                    dry_run=dry_run,
                )
            )

    results.append(
        {
            "user_principal_name": upn,
            "create_user": created,
            "assign_group": group_results,
        }
    )

print(json.dumps({"dry_run": dry_run, "count": len(results), "results": results}, indent=2))
