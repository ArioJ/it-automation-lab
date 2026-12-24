import json
from typing import Any

from mcp.server import MCPServer

from utils import lab

mcp = MCPServer("onboarding-agent", log_level="WARNING")


def _result(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2)


def _audit(action: str, target: str, payload: dict[str, Any]) -> str:
    if payload.get("ok") is False:
        outcome = payload.get("error", "error")
    elif payload.get("dry_run") is True:
        outcome = "dry_run"
    elif payload.get("changed") is False:
        outcome = "unchanged"
    else:
        outcome = payload.get("message", "ok")
    lab.log_audit_line(action, target, str(outcome))
    return _result(payload)


@mcp.tool()
def ping_lab() -> str:
    """Return a short ready message for the mock lab."""
    payload = lab.ping_lab()
    lab.log_audit_line("ping_lab", "lab", payload["message"])
    return payload["message"]


@mcp.tool()
def create_user(
    user_principal_name: str,
    display_name: str,
    employee_id: str,
    department: str,
    dry_run: bool = True,
) -> str:
    """Create a mock AD user in mock_data/ad_users.json. dry_run defaults to True."""
    payload = lab.create_user(
        user_principal_name=user_principal_name,
        display_name=display_name,
        employee_id=employee_id,
        department=department,
        dry_run=dry_run,
    )
    return _audit("create_user", user_principal_name, payload)


@mcp.tool()
def request_disable_user(user_principal_name: str, dry_run: bool = True) -> str:
    """Request account disable by writing pending.json only. approve.py is the human approval step."""
    payload = lab.request_disable_user(user_principal_name=user_principal_name, dry_run=dry_run)
    return _audit("request_disable_user", user_principal_name, payload)


@mcp.tool()
def create_group(group_name: str, dry_run: bool = True) -> str:
    """Create an allow-listed Entra security group. dry_run defaults to True."""
    payload = lab.create_group(group_name=group_name, dry_run=dry_run)
    return _audit("create_group", group_name, payload)


@mcp.tool()
def assign_group(user_principal_name: str, group_name: str, dry_run: bool = True) -> str:
    """Assign an allow-listed mock AD group. Groups outside ALLOWED_GROUPS are denied."""
    payload = lab.assign_group(
        user_principal_name=user_principal_name,
        group_name=group_name,
        dry_run=dry_run,
    )
    return _audit("assign_group", f"{user_principal_name}:{group_name}", payload)


@mcp.tool()
def assign_licence(
    user_principal_name: str,
    licence_sku: str = "ENTERPRISEPACK",
    dry_run: bool = True,
) -> str:
    """Assign a mock Microsoft 365 licence. dry_run defaults to True."""
    payload = lab.assign_licence(
        user_principal_name=user_principal_name,
        licence_sku=licence_sku,
        dry_run=dry_run,
    )
    return _audit("assign_licence", f"{user_principal_name}:{licence_sku}", payload)


@mcp.tool()
def check_user_devices(user_principal_name: str) -> str:
    """List devices for a user. contoso.com uses mock data; ArioLab uses read-only Graph."""
    payload = lab.check_user_devices(user_principal_name=user_principal_name)
    return _audit("check_user_devices", user_principal_name, payload)


@mcp.tool()
def request_device_lock(device_id: str, dry_run: bool = True) -> str:
    """Request a device lock by writing pending.json only. approve.py is the human approval step."""
    payload = lab.request_device_lock(device_id=device_id, dry_run=dry_run)
    return _audit("request_device_lock", device_id, payload)


@mcp.tool()
def create_jira_ticket(summary: str, dry_run: bool = True) -> str:
    """Create a Jira ticket. Uses the Jira trial when env vars are set. dry_run defaults to True."""
    payload = lab.create_jira_ticket(summary=summary, dry_run=dry_run)
    return _audit("create_jira_ticket", summary, payload)


@mcp.tool()
def link_runbook(ticket_key: str, event_type: str, dry_run: bool = True) -> str:
    """Link a mock Confluence runbook URL onto a mock Jira ticket. dry_run defaults to True."""
    payload = lab.link_runbook(ticket_key=ticket_key, event_type=event_type, dry_run=dry_run)
    return _audit("link_runbook", f"{ticket_key}:{event_type}", payload)


@mcp.tool()
def log_audit(action: str, target: str, result: str, dry_run: bool = True) -> str:
    """Write a mock audit line. Secrets are redacted. dry_run defaults to True."""
    payload = lab.log_audit(action=action, target=target, result=result, dry_run=dry_run)
    return _audit("log_audit", target, payload)


if __name__ == "__main__":
    mcp.run()
