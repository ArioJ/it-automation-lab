import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
event = json.loads(path.read_text())

print(event["event_type"])
print(event["employee_id"])
print(event["user_principal_name"])
