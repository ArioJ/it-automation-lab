"""Shared mock-lab operations for the MCP server and sub-agents.

This module never prints. The stdio MCP server imports it, and stdout is
reserved for the MCP transport.
"""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
MOCK_DATA = ROOT / "mock_data"
AUDIT_LOG = ROOT / "audit.log"
PENDING_PATH = ROOT / "pending.json"
DOMAIN = "contoso.com"
ALLOWED_GROUPS = ["IT-Support", "All-Employees"]
DEFAULT_LICENCE_SKU = "ENTERPRISEPACK"
JIRA_ENV_KEYS = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY")

_SECRET_PATTERN = re.compile(
    r"(password|passwd|secret|token|credential|api[_-]?key|authorization)",
    re.IGNORECASE,
)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _load_lab_env() -> None:
    load_dotenv(ROOT / ".env", override=True)


def _jira_api_token() -> str:
    _load_lab_env()
    return os.getenv("JIRA_API_TOKEN", "").strip()


def _safe_text(value: Any) -> str:
    text = "" if value is None else str(value)
    token = _jira_api_token()
    if token:
        text = text.replace(token, "[redacted]")
    if _SECRET_PATTERN.search(text):
        return "[redacted]"
    return text.replace("\n", " ").strip()


def log_audit_line(action: str, target: str, result: str) -> str:
    line = (
        f"{datetime.now(timezone.utc).isoformat()} "
        f"action={_safe_text(action)} "
        f"target={_safe_text(target)} "
        f"result={_safe_text(result)}\n"
    )
    with AUDIT_LOG.open("a", encoding="utf-8") as handle:
        handle.write(line)
    return line.rstrip("\n")


def _require_contoso_upn(user_principal_name: str) -> str | None:
    upn = (user_principal_name or "").strip().lower()
    if not upn.endswith(f"@{DOMAIN}"):
        return None
    return upn


def ping_lab() -> dict[str, Any]:
    return {"ok": True, "message": "onboarding-agent mock lab ready"}


def create_user(
    user_principal_name: str,
    display_name: str,
    employee_id: str,
    department: str,
    dry_run: bool = True,
) -> dict[str, Any]:
    raw = (user_principal_name or "").strip()
    if "@" not in raw:
        return {
            "ok": False,
            "dry_run": dry_run,
            "error": "user_principal_name must include a domain",
        }

    from utils.graph_readonly import (
        create_directory_user,
        find_user_by_upn,
        graph_configured,
        load_env,
    )

    load_env()
    graph_domain = os.environ.get("GRAPH_DOMAIN", "ArioLab.onmicrosoft.com")
    domain = raw.split("@", 1)[1]

    if domain.lower() == str(DOMAIN).lower():
        upn = _require_contoso_upn(raw)
        if upn is None:
            return {
                "ok": False,
                "dry_run": dry_run,
                "error": f"user_principal_name must use @{DOMAIN}",
            }

        path = MOCK_DATA / "ad_users.json"
        data = _read_json(path)
        existing = next((user for user in data["users"] if user["user_principal_name"] == upn), None)
        planned = {
            "employee_id": employee_id,
            "display_name": display_name,
            "user_principal_name": upn,
            "department": department,
            "enabled": True,
        }

        if existing is not None:
            return {
                "ok": True,
                "backend": "mock",
                "dry_run": dry_run,
                "changed": False,
                "message": "already exists, no changes written",
                "user": existing,
            }
        if dry_run:
            return {
                "ok": True,
                "backend": "mock",
                "dry_run": True,
                "changed": False,
                "message": "would create user, no changes written",
                "user": planned,
            }

        data["users"].append(planned)
        _write_json(path, data)
        return {
            "ok": True,
            "backend": "mock",
            "dry_run": False,
            "changed": True,
            "message": "user created",
            "user": planned,
        }

    if domain.lower() == graph_domain.lower():
        if not graph_configured():
            return {"ok": False, "dry_run": dry_run, "error": "Graph environment is not configured"}

        planned = {
            "employee_id": employee_id,
            "display_name": display_name,
            "user_principal_name": raw,
            "department": department,
            "enabled": True,
            "usage_location": "DE",
        }
        try:
            existing = find_user_by_upn(raw)
        except Exception as exc:
            return {"ok": False, "backend": "graph", "dry_run": dry_run, "error": str(exc)}

        if existing is not None:
            return {
                "ok": True,
                "backend": "graph",
                "dry_run": dry_run,
                "changed": False,
                "message": "already exists, no changes written",
                "user": existing,
            }
        if dry_run:
            return {
                "ok": True,
                "backend": "graph",
                "dry_run": True,
                "changed": False,
                "message": "would create user in Entra ID, no changes written",
                "user": planned,
            }

        import secrets

        password = "Lab-" + secrets.token_urlsafe(12) + "aA1"
        try:
            created = create_directory_user(raw, display_name, employee_id, department, password)
        except Exception as exc:
            return {"ok": False, "backend": "graph", "dry_run": False, "error": str(exc)}

        secret_path = Path(__file__).resolve().parent.parent / "initial_passwords.local.json"
        stored = {}
        if secret_path.exists():
            stored = json.loads(secret_path.read_text())
        stored[raw] = {
            "force_change_next_signin": True,
            "temporary_password": password,
        }
        secret_path.write_text(json.dumps(stored, indent=2) + "\n")
        return {
            "ok": True,
            "backend": "graph",
            "dry_run": False,
            "changed": True,
            "message": "user created in Entra ID",
            "user": {
                "id": created.get("id"),
                "display_name": created.get("displayName"),
                "user_principal_name": created.get("userPrincipalName"),
                "department": created.get("department"),
                "employee_id": created.get("employeeId"),
                "enabled": created.get("accountEnabled"),
            },
        }

    return {
        "ok": False,
        "dry_run": dry_run,
        "error": f"user_principal_name must use @{DOMAIN} or @{graph_domain}",
    }


def request_disable_user(user_principal_name: str, dry_run: bool = True) -> dict[str, Any]:
    upn = _require_contoso_upn(user_principal_name)
    if upn is None:
        return {
            "ok": False,
            "dry_run": dry_run,
            "error": f"user_principal_name must use @{DOMAIN}",
        }

    data = _read_json(MOCK_DATA / "ad_users.json")
    user = next((item for item in data["users"] if item["user_principal_name"] == upn), None)
    if user is None:
        return {"ok": False, "dry_run": dry_run, "error": "not found", "user_principal_name": upn}

    pending = {
        "action": "disable_user",
        "user_principal_name": upn,
        "status": "pending",
    }
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "changed": False,
            "message": "would write pending.json, account stays unchanged",
            "currently_enabled": user["enabled"],
            "pending": pending,
        }

    _write_json(PENDING_PATH, pending)
    return {
        "ok": True,
        "dry_run": False,
        "changed": True,
        "message": "wrote pending.json, account still enabled until approve.py",
        "currently_enabled": user["enabled"],
        "pending": pending,
    }


def create_group(group_name: str, dry_run: bool = True) -> dict[str, Any]:
    if group_name not in ALLOWED_GROUPS:
        return {
            "ok": False,
            "dry_run": dry_run,
            "changed": False,
            "error": "denied: group not in ALLOWED_GROUPS",
            "allowed_groups": ALLOWED_GROUPS,
            "group_name": group_name,
        }

    from utils.graph_readonly import create_security_group, find_group_by_name, graph_configured, load_env

    load_env()
    if not graph_configured():
        return {"ok": False, "dry_run": dry_run, "error": "Graph environment is not configured"}

    try:
        existing = find_group_by_name(group_name)
    except Exception as exc:
        return {"ok": False, "backend": "graph", "dry_run": dry_run, "error": str(exc)}

    if existing is not None:
        return {
            "ok": True,
            "backend": "graph",
            "dry_run": dry_run,
            "changed": False,
            "message": "already exists, no changes written",
            "group": existing,
        }
    if dry_run:
        return {
            "ok": True,
            "backend": "graph",
            "dry_run": True,
            "changed": False,
            "message": "would create security group in Entra ID, no changes written",
            "group_name": group_name,
        }

    try:
        created = create_security_group(group_name)
    except Exception as exc:
        return {"ok": False, "backend": "graph", "dry_run": False, "error": str(exc)}
    return {
        "ok": True,
        "backend": "graph",
        "dry_run": False,
        "changed": True,
        "message": "security group created in Entra ID",
        "group": created,
    }


def assign_group(user_principal_name: str, group_name: str, dry_run: bool = True) -> dict[str, Any]:
    raw = (user_principal_name or "").strip()
    if "@" not in raw:
        return {"ok": False, "dry_run": dry_run, "error": "user_principal_name must include a domain"}

    if group_name not in ALLOWED_GROUPS:
        return {
            "ok": False,
            "dry_run": dry_run,
            "changed": False,
            "error": "denied: group not in ALLOWED_GROUPS",
            "allowed_groups": ALLOWED_GROUPS,
            "group_name": group_name,
        }

    from utils.graph_readonly import (
        add_group_member,
        find_group_by_name,
        find_user_by_upn,
        graph_configured,
        group_has_member,
        load_env,
    )

    load_env()
    graph_domain = os.environ.get("GRAPH_DOMAIN", "ArioLab.onmicrosoft.com")
    domain = raw.split("@", 1)[1]

    if domain.lower() == str(DOMAIN).lower():
        upn = _require_contoso_upn(raw)
        if upn is None:
            return {
                "ok": False,
                "dry_run": dry_run,
                "error": f"user_principal_name must use @{DOMAIN}",
            }

        path = MOCK_DATA / "ad_groups.json"
        data = _read_json(path)
        group = next((item for item in data["groups"] if item["name"] == group_name), None)
        if group is None:
            return {"ok": False, "dry_run": dry_run, "error": "group not found", "group_name": group_name}

        if upn in group["members"]:
            return {
                "ok": True,
                "backend": "mock",
                "dry_run": dry_run,
                "changed": False,
                "message": "already a member, no changes written",
                "user_principal_name": upn,
                "group_name": group_name,
            }
        if dry_run:
            return {
                "ok": True,
                "backend": "mock",
                "dry_run": True,
                "changed": False,
                "message": "allowed, no changes written",
                "user_principal_name": upn,
                "group_name": group_name,
            }

        group["members"].append(upn)
        _write_json(path, data)
        return {
            "ok": True,
            "backend": "mock",
            "dry_run": False,
            "changed": True,
            "message": "member added",
            "user_principal_name": upn,
            "group_name": group_name,
        }

    if domain.lower() == graph_domain.lower():
        if not graph_configured():
            return {"ok": False, "dry_run": dry_run, "error": "Graph environment is not configured"}
        try:
            user = find_user_by_upn(raw)
            group = find_group_by_name(group_name)
        except Exception as exc:
            return {"ok": False, "backend": "graph", "dry_run": dry_run, "error": str(exc)}
        if user is None:
            return {"ok": False, "backend": "graph", "dry_run": dry_run, "error": "user not found", "user_principal_name": raw}
        if group is None:
            return {"ok": False, "backend": "graph", "dry_run": dry_run, "error": "group not found", "group_name": group_name}
        try:
            already = group_has_member(group["id"], user["id"])
        except Exception as exc:
            return {"ok": False, "backend": "graph", "dry_run": dry_run, "error": str(exc)}
        if already:
            return {
                "ok": True,
                "backend": "graph",
                "dry_run": dry_run,
                "changed": False,
                "message": "already a member, no changes written",
                "user_principal_name": raw,
                "group_name": group_name,
            }
        if dry_run:
            return {
                "ok": True,
                "backend": "graph",
                "dry_run": True,
                "changed": False,
                "message": "would add member in Entra ID, no changes written",
                "user_principal_name": raw,
                "group_name": group_name,
            }
        try:
            add_group_member(group["id"], user["id"])
        except Exception as exc:
            return {"ok": False, "backend": "graph", "dry_run": False, "error": str(exc)}
        return {
            "ok": True,
            "backend": "graph",
            "dry_run": False,
            "changed": True,
            "message": "member added in Entra ID",
            "user_principal_name": raw,
            "group_name": group_name,
        }

    return {
        "ok": False,
        "dry_run": dry_run,
        "error": f"user_principal_name must use @{DOMAIN} or @{graph_domain}",
    }


def assign_licence(
    user_principal_name: str,
    licence_sku: str = DEFAULT_LICENCE_SKU,
    dry_run: bool = True,
) -> dict[str, Any]:
    upn = _require_contoso_upn(user_principal_name)
    if upn is None:
        return {
            "ok": False,
            "dry_run": dry_run,
            "error": f"user_principal_name must use @{DOMAIN}",
        }

    path = MOCK_DATA / "licences.json"
    data = _read_json(path)
    licence = next((item for item in data["licences"] if item["sku"] == licence_sku), None)
    if licence is None:
        return {
            "ok": False,
            "dry_run": dry_run,
            "error": "licence sku not found",
            "licence_sku": licence_sku,
        }

    if upn in licence["assigned_to"]:
        return {
            "ok": True,
            "dry_run": dry_run,
            "changed": False,
            "message": "licence already assigned, no changes written",
            "user_principal_name": upn,
            "licence": licence,
        }
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "changed": False,
            "message": "would assign licence, no changes written",
            "user_principal_name": upn,
            "licence_sku": licence_sku,
            "licence_name": licence["name"],
        }

    licence["assigned_to"].append(upn)
    _write_json(path, data)
    return {
        "ok": True,
        "dry_run": False,
        "changed": True,
        "message": "licence assigned",
        "user_principal_name": upn,
        "licence_sku": licence_sku,
        "licence_name": licence["name"],
    }


def check_user_devices(user_principal_name: str) -> dict[str, Any]:
    raw = (user_principal_name or "").strip()
    if "@" not in raw:
        return {"ok": False, "error": "user_principal_name must include a domain"}

    from utils.graph_readonly import graph_configured, list_user_devices, load_env

    load_env()
    graph_domain = os.environ.get("GRAPH_DOMAIN", "ArioLab.onmicrosoft.com")
    domain = raw.split("@", 1)[1]

    if domain.lower() == str(DOMAIN).lower():
        upn = _require_contoso_upn(raw)
        if upn is None:
            return {"ok": False, "error": f"user_principal_name must use @{DOMAIN}"}
        data = _read_json(MOCK_DATA / "devices.json")
        matches = [device for device in data["devices"] if device["user_principal_name"] == upn]
        return {
            "ok": True,
            "backend": "mock",
            "user_principal_name": upn,
            "device_count": len(matches),
            "devices": matches,
        }

    if domain.lower() == graph_domain.lower():
        if not graph_configured():
            return {"ok": False, "error": "Graph environment is not configured"}
        try:
            graph_devices = list_user_devices(raw)
        except Exception as exc:
            status = getattr(exc, "code", None)
            detail = f"HTTP {status}" if status else type(exc).__name__
            return {"ok": False, "error": f"graph device lookup failed: {detail}"}

        matches = []
        for device in graph_devices:
            matches.append(
                {
                    "device_id": device.get("id") or device.get("deviceName"),
                    "hostname": device.get("deviceName"),
                    "source": "intune",
                    "operating_system": device.get("operatingSystem"),
                    "compliance_state": device.get("complianceState"),
                    "user_principal_name": device.get("userPrincipalName"),
                    "locked": None,
                }
            )
        return {
            "ok": True,
            "backend": "graph",
            "user_principal_name": raw,
            "device_count": len(matches),
            "devices": matches,
        }

    return {
        "ok": False,
        "error": f"user_principal_name must use @{DOMAIN} or @{graph_domain}",
    }


def request_device_lock(device_id: str, dry_run: bool = True) -> dict[str, Any]:
    data = _read_json(MOCK_DATA / "devices.json")
    device = next((item for item in data["devices"] if item["device_id"] == device_id), None)
    if device is None:
        return {"ok": False, "dry_run": dry_run, "error": "not found", "device_id": device_id}

    pending = {
        "action": "lock_device",
        "device_id": device_id,
        "status": "pending",
    }
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "changed": False,
            "message": "would write pending.json, device stays unchanged",
            "currently_locked": device["locked"],
            "device": device,
            "pending": pending,
        }

    _write_json(PENDING_PATH, pending)
    return {
        "ok": True,
        "dry_run": False,
        "changed": True,
        "message": "wrote pending.json, device still unlocked until approve.py",
        "currently_locked": device["locked"],
        "pending": pending,
    }


def _jira_settings() -> dict[str, str] | None:
    _load_lab_env()
    settings = {
        "base_url": os.getenv("JIRA_BASE_URL", "").strip().rstrip("/"),
        "email": os.getenv("JIRA_EMAIL", "").strip(),
        "api_token": os.getenv("JIRA_API_TOKEN", "").strip(),
        "project_key": os.getenv("JIRA_PROJECT_KEY", "").strip(),
    }
    if not all(os.getenv(key, "").strip() for key in JIRA_ENV_KEYS):
        return None
    return settings


def _create_mock_jira_ticket(summary: str, dry_run: bool = True) -> dict[str, Any]:
    path = MOCK_DATA / "jira_tickets.json"
    data = _read_json(path)
    existing = next((ticket for ticket in data["tickets"] if ticket["summary"] == summary), None)
    if existing is not None:
        return {
            "ok": True,
            "dry_run": dry_run,
            "changed": False,
            "backend": "mock",
            "message": "already exists, no changes written",
            "ticket": existing,
        }

    planned = {
        "key": f"IT-{len(data['tickets']) + 1}",
        "summary": summary,
        "status": "Open",
    }
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "changed": False,
            "backend": "mock",
            "message": "would create ticket, no changes written",
            "ticket": planned,
        }

    data["tickets"].append(planned)
    _write_json(path, data)
    return {
        "ok": True,
        "dry_run": False,
        "changed": True,
        "backend": "mock",
        "message": "ticket created",
        "ticket": planned,
    }


def _post_jira_issue(settings: dict[str, str], summary: str) -> dict[str, Any]:
    url = f"{settings['base_url']}/rest/api/3/issue"
    auth = base64.b64encode(f"{settings['email']}:{settings['api_token']}".encode("utf-8")).decode("ascii")
    payload = {
        "fields": {
            "project": {"key": settings["project_key"]},
            "summary": summary,
            "issuetype": {"name": "Task"},
        }
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Basic {auth}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = _safe_text(exc.read().decode("utf-8", errors="replace"))
        return {
            "ok": False,
            "dry_run": False,
            "changed": False,
            "backend": "jira",
            "error": f"Jira create failed with HTTP {exc.code}",
            "detail": detail,
            "project_key": settings["project_key"],
        }
    except urllib.error.URLError as exc:
        return {
            "ok": False,
            "dry_run": False,
            "changed": False,
            "backend": "jira",
            "error": "Jira create failed",
            "detail": _safe_text(exc.reason),
            "project_key": settings["project_key"],
        }

    return {
        "ok": True,
        "dry_run": False,
        "changed": True,
        "backend": "jira",
        "message": "ticket created",
        "ticket": {
            "key": body.get("key"),
            "id": body.get("id"),
            "summary": summary,
            "status": "Open",
            "project_key": settings["project_key"],
        },
    }


def create_jira_ticket(summary: str, dry_run: bool = True) -> dict[str, Any]:
    settings = _jira_settings()
    if settings is None:
        return _create_mock_jira_ticket(summary=summary, dry_run=dry_run)

    planned = {
        "summary": summary,
        "status": "Open",
        "project_key": settings["project_key"],
    }
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "changed": False,
            "backend": "jira",
            "message": "would create Jira issue, no issue created",
            "ticket": planned,
        }

    return _post_jira_issue(settings, summary)


def link_runbook(ticket_key: str, event_type: str, dry_run: bool = True) -> dict[str, Any]:
    runbooks = _read_json(MOCK_DATA / "confluence_runbooks.json")
    tickets_path = MOCK_DATA / "jira_tickets.json"
    tickets = _read_json(tickets_path)
    runbook = next((item for item in runbooks["runbooks"] if item["event_type"] == event_type), None)
    ticket = next((item for item in tickets["tickets"] if item["key"] == ticket_key), None)

    if runbook is None:
        return {"ok": False, "dry_run": dry_run, "error": "runbook not found", "event_type": event_type}
    if ticket is None:
        return {"ok": False, "dry_run": dry_run, "error": "ticket not found", "ticket_key": ticket_key}

    if ticket.get("runbook_url") == runbook["url"]:
        return {
            "ok": True,
            "dry_run": dry_run,
            "changed": False,
            "message": "already linked, no changes written",
            "ticket_key": ticket_key,
            "runbook_url": runbook["url"],
        }
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "changed": False,
            "message": "would link runbook, no changes written",
            "ticket_key": ticket_key,
            "runbook_url": runbook["url"],
        }

    ticket["runbook_url"] = runbook["url"]
    _write_json(tickets_path, tickets)
    return {
        "ok": True,
        "dry_run": False,
        "changed": True,
        "message": "runbook linked",
        "ticket_key": ticket_key,
        "runbook_url": runbook["url"],
    }


def log_audit(action: str, target: str, result: str, dry_run: bool = True) -> dict[str, Any]:
    preview = (
        f"action={_safe_text(action)} "
        f"target={_safe_text(target)} "
        f"result={_safe_text(result)}"
    )
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "changed": False,
            "message": "would write audit.log, no changes written",
            "entry": preview,
        }

    line = log_audit_line(action, target, result)
    return {
        "ok": True,
        "dry_run": False,
        "changed": True,
        "message": "audit logged",
        "entry": line,
    }


def read_event(event_path: str) -> dict[str, Any]:
    path = Path(event_path)
    if not path.is_absolute():
        path = ROOT / path
    return _read_json(path)
