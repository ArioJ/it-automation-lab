from __future__ import annotations

from typing import Any

from agents.access import AccessAgent
from agents.device import DeviceAgent
from agents.identity import IdentityAgent
from agents.ticket_audit import TicketAuditAgent
from utils import lab


class Orchestrator:
    """Routes joiner and leaver work to Identity, Access, Device, and Ticket/Audit."""

    def __init__(self) -> None:
        self.identity = IdentityAgent()
        self.access = AccessAgent()
        self.device = DeviceAgent()
        self.ticket_audit = TicketAuditAgent()

    def visible_tools(self) -> dict[str, list[str]]:
        return {
            "identity": self.identity.list_tools(),
            "access": self.access.list_tools(),
            "device": self.device.list_tools(),
            "ticket_audit": self.ticket_audit.list_tools(),
        }

    def run_joiner(self, event_path: str = "events/joiner.json", dry_run: bool = True) -> dict[str, Any]:
        event = lab.read_event(event_path)
        upn = event["user_principal_name"]
        summary = f"{event['event_type']} {upn}"

        created = self.identity.call(
            "create_user",
            user_principal_name=upn,
            display_name=event["display_name"],
            employee_id=event["employee_id"],
            department=event["department"],
            dry_run=dry_run,
        )
        groups = [
            self.access.call(
                "assign_group",
                user_principal_name=upn,
                group_name=group_name,
                dry_run=dry_run,
            )
            for group_name in lab.ALLOWED_GROUPS
        ]
        licence = self.access.call(
            "assign_licence",
            user_principal_name=upn,
            dry_run=dry_run,
        )
        ticket = self.ticket_audit.call("create_jira_ticket", summary=summary, dry_run=dry_run)
        ticket_key = ticket.get("ticket", {}).get("key", "IT-1")
        runbook = self.ticket_audit.call(
            "link_runbook",
            ticket_key=ticket_key,
            event_type=event["event_type"],
            dry_run=dry_run,
        )
        audit = self.ticket_audit.call(
            "log_audit",
            action="joiner",
            target=upn,
            result="dry_run" if dry_run else "completed",
            dry_run=dry_run,
        )
        return {
            "event": event,
            "dry_run": dry_run,
            "identity": created,
            "access": {"groups": groups, "licence": licence},
            "ticket_audit": {"ticket": ticket, "runbook": runbook, "audit": audit},
        }

    def run_leaver(self, event_path: str = "events/leaver.json", dry_run: bool = True) -> dict[str, Any]:
        event = lab.read_event(event_path)
        upn = event["user_principal_name"]
        devices = self.device.call("check_user_devices", user_principal_name=upn)
        disable = self.identity.call(
            "request_disable_user",
            user_principal_name=upn,
            dry_run=dry_run,
        )
        locks = [
            self.device.call(
                "request_device_lock",
                device_id=device["device_id"],
                dry_run=dry_run,
            )
            for device in devices.get("devices", [])
        ]
        ticket = self.ticket_audit.call(
            "create_jira_ticket",
            summary=f"{event['event_type']} {upn}",
            dry_run=dry_run,
        )
        return {
            "event": event,
            "dry_run": dry_run,
            "device": {"inventory": devices, "lock_requests": locks},
            "identity": disable,
            "ticket_audit": ticket,
            "approval": "Stop here. A human runs python approve.py to approve pending.json.",
        }
