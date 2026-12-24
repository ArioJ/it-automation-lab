import json
from pathlib import Path

pending_path = Path("pending.json")
pending = json.loads(pending_path.read_text())

if pending.get("status") != "pending":
    print("nothing to approve")
elif pending.get("action") == "disable_user":
    ad_path = Path("mock_data/ad_users.json")
    data = json.loads(ad_path.read_text())
    upn = pending["user_principal_name"]
    for user in data["users"]:
        if user["user_principal_name"] == upn:
            user["enabled"] = False
            pending["status"] = "approved"
            ad_path.write_text(json.dumps(data, indent=2) + "\n")
            pending_path.write_text(json.dumps(pending, indent=2) + "\n")
            print("approved disable:", upn)
            break
    else:
        print("not found")
elif pending.get("action") == "lock_device":
    devices_path = Path("mock_data/devices.json")
    data = json.loads(devices_path.read_text())
    device_id = pending["device_id"]
    for device in data["devices"]:
        if device["device_id"] == device_id:
            device["locked"] = True
            pending["status"] = "approved"
            devices_path.write_text(json.dumps(data, indent=2) + "\n")
            pending_path.write_text(json.dumps(pending, indent=2) + "\n")
            print("approved lock:", device_id)
            break
    else:
        print("not found")
else:
    print("unknown action")
