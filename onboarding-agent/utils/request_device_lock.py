import json
import sys
from pathlib import Path

dry_run = "--apply" not in sys.argv
device_id = sys.argv[1]
data = json.loads(Path("mock_data/devices.json").read_text())
device = next((item for item in data["devices"] if item["device_id"] == device_id), None)

print("dry_run:", dry_run)
print("device:", device_id)

if device is None:
    print("not found")
elif dry_run:
    print("hostname:", device["hostname"])
    print("currently locked:", device["locked"])
    print("no changes written")
else:
    pending = {
        "action": "lock_device",
        "device_id": device_id,
        "status": "pending",
    }
    Path("pending.json").write_text(json.dumps(pending, indent=2) + "\n")
    print("wrote pending.json")
    print("device still locked:", device["locked"])
