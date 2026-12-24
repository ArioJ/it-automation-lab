import json
import sys

from agents.orchestrator import Orchestrator


def main() -> None:
    event_type = sys.argv[1] if len(sys.argv) > 1 else "joiner"
    dry_run = "--apply" not in sys.argv
    orchestrator = Orchestrator()

    if event_type == "tools":
        print(json.dumps(orchestrator.visible_tools(), indent=2))
        return
    if event_type == "joiner":
        result = orchestrator.run_joiner(dry_run=dry_run)
    elif event_type == "leaver":
        result = orchestrator.run_leaver(dry_run=dry_run)
    else:
        print("usage: python orchestrator.py [joiner|leaver|tools] [--apply]")
        return

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
