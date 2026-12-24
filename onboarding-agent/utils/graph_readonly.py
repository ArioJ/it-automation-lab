import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def graph_configured():
    load_env()
    return all(
        os.environ.get(name)
        for name in ("GRAPH_TENANT_ID", "GRAPH_CLIENT_ID", "GRAPH_CLIENT_SECRET")
    )


def get_token():
    load_env()
    tenant = os.environ["GRAPH_TENANT_ID"]
    body = urllib.parse.urlencode(
        {
            "client_id": os.environ["GRAPH_CLIENT_ID"],
            "client_secret": os.environ["GRAPH_CLIENT_SECRET"],
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        }
    ).encode()
    req = urllib.request.Request(
        f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
        data=body,
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())["access_token"]


def graph_get(path):
    token = get_token()
    req = urllib.request.Request(
        "https://graph.microsoft.com/v1.0" + path,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def list_users(top=5):
    data = graph_get(f"/users?$select=displayName,userPrincipalName&$top={int(top)}")
    return data.get("value", [])


def list_user_devices(user_principal_name):
    escaped = user_principal_name.replace("'", "''")
    query = urllib.parse.urlencode(
        {
            "$filter": f"userPrincipalName eq '{escaped}'",
            "$select": "deviceName,operatingSystem,userPrincipalName,complianceState",
        }
    )
    data = graph_get("/deviceManagement/managedDevices?" + query)
    return data.get("value", [])

def graph_request(method, path, body=None):
    import urllib.error

    token = get_token()
    data = None if body is None else json.dumps(body).encode()
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        "https://graph.microsoft.com/v1.0" + path,
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode()
        try:
            parsed = json.loads(detail)
            message = parsed.get("error", {}).get("message", detail)
            code = parsed.get("error", {}).get("code", "")
        except Exception:
            message = detail
            code = ""
        raise RuntimeError(f"HTTP {exc.code} {code}: {message}") from exc


def find_user_by_upn(user_principal_name):
    import urllib.error
    import urllib.parse

    encoded = urllib.parse.quote(user_principal_name)
    try:
        return graph_request(
            "GET",
            f"/users/{encoded}?$select=id,displayName,userPrincipalName,department,employeeId,accountEnabled",
        )
    except RuntimeError as exc:
        if str(exc).startswith("HTTP 404"):
            return None
        raise


def create_directory_user(user_principal_name, display_name, employee_id, department, password):
    mail_nickname = user_principal_name.split("@", 1)[0]
    return graph_request(
        "POST",
        "/users",
        {
            "accountEnabled": True,
            "displayName": display_name,
            "mailNickname": mail_nickname,
            "userPrincipalName": user_principal_name,
            "department": department,
            "employeeId": employee_id,
            "usageLocation": "DE",
            "passwordProfile": {
                "forceChangePasswordNextSignIn": True,
                "password": password,
            },
        },
    )

def find_group_by_name(group_name):
    escaped = group_name.replace("'", "''")
    query = urllib.parse.urlencode(
        {
            "$filter": f"displayName eq '{escaped}'",
            "$select": "id,displayName,mailNickname,securityEnabled",
        }
    )
    data = graph_request("GET", "/groups?" + query)
    values = data.get("value", [])
    return values[0] if values else None


def create_security_group(group_name):
    mail_nickname = "".join(ch for ch in group_name if ch.isalnum())
    return graph_request(
        "POST",
        "/groups",
        {
            "displayName": group_name,
            "mailEnabled": False,
            "mailNickname": mail_nickname,
            "securityEnabled": True,
        },
    )


def group_has_member(group_id, user_id):
    data = graph_request("GET", f"/groups/{group_id}/members?$select=id")
    return any(member.get("id") == user_id for member in data.get("value", []))


def add_group_member(group_id, user_id):
    return graph_request(
        "POST",
        f"/groups/{group_id}/members/$ref",
        {"@odata.id": f"https://graph.microsoft.com/v1.0/directoryObjects/{user_id}"},
    )
