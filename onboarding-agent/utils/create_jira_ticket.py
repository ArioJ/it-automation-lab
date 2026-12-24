import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.lab import create_jira_ticket

dry_run = "--apply" not in sys.argv
event = json.loads((ROOT / "events" / "joiner.json").read_text(encoding="utf-8"))
summary = f"{event['event_type']} {event['user_principal_name']}"
result = create_jira_ticket(summary=summary, dry_run=dry_run)

print("dry_run:", dry_run)
print(json.dumps(result, indent=2))
