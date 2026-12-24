import json
import sys
from pathlib import Path

dry_run = "--apply" not in sys.argv
event = json.loads(Path("events/joiner.json").read_text())
runbooks = json.loads(Path("mock_data/confluence_runbooks.json").read_text())
tickets_path = Path("mock_data/jira_tickets.json")
tickets = json.loads(tickets_path.read_text())

runbook = next(item for item in runbooks["runbooks"] if item["event_type"] == event["event_type"])
ticket = tickets["tickets"][0]

print("dry_run:", dry_run)
print("ticket:", ticket["key"])
print("runbook:", runbook["url"])

if ticket.get("runbook_url") == runbook["url"]:
    print("already linked, no changes written")
elif dry_run:
    print("no changes written")
else:
    ticket["runbook_url"] = runbook["url"]
    tickets_path.write_text(json.dumps(tickets, indent=2) + "\n")
    print("runbook linked")
