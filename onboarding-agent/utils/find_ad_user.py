import json
import sys
from pathlib import Path

upn = sys.argv[1]
data = json.loads(Path("mock_data/ad_users.json").read_text())

for user in data["users"]:
    if user["user_principal_name"] == upn:
        print("found")
        print(user["display_name"])
        print(user["enabled"])
        break
else:
    print("not found")
