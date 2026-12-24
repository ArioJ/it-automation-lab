import json
import sys
from pathlib import Path

dry_run = "--apply" not in sys.argv
licence_sku = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "ENTERPRISEPACK"
event = json.loads(Path("events/joiner.json").read_text())
upn = event["user_principal_name"]
licences_path = Path("mock_data/licences.json")
data = json.loads(licences_path.read_text())

print("dry_run:", dry_run)
print("user:", upn)
print("licence:", licence_sku)

licence = next((item for item in data["licences"] if item["sku"] == licence_sku), None)

if licence is None:
    print("licence sku not found")
elif upn in licence["assigned_to"]:
    print("already assigned, no changes written")
elif dry_run:
    print("no changes written")
else:
    licence["assigned_to"].append(upn)
    licences_path.write_text(json.dumps(data, indent=2) + "\n")
    print("licence assigned")
