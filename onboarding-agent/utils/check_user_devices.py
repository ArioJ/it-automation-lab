import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.lab import check_user_devices

upn = sys.argv[1]
print(json.dumps(check_user_devices(upn), indent=2))
