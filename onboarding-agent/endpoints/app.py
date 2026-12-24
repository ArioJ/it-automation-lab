from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from utils.lab import assign_group, check_user_devices, create_group, create_user

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"

app = FastAPI(title="Onboarding workflow lab")
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


class CreateUserRequest(BaseModel):
    user_principal_name: str
    display_name: str
    employee_id: str
    department: str
    dry_run: bool = True


class CreateGroupRequest(BaseModel):
    group_name: str
    dry_run: bool = True


class AssignGroupRequest(BaseModel):
    user_principal_name: str
    group_name: str
    dry_run: bool = True


class DeviceLookupRequest(BaseModel):
    user_principal_name: str


class BatchUser(BaseModel):
    employee_id: str
    display_name: str
    user_principal_name: str
    department: str
    groups: list[str] = Field(default_factory=list)


class BatchRequest(BaseModel):
    users: list[BatchUser]
    dry_run: bool = True


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


@app.post("/api/create-user")
def api_create_user(body: CreateUserRequest) -> dict[str, Any]:
    return create_user(
        user_principal_name=body.user_principal_name,
        display_name=body.display_name,
        employee_id=body.employee_id,
        department=body.department,
        dry_run=body.dry_run,
    )


@app.post("/api/create-group")
def api_create_group(body: CreateGroupRequest) -> dict[str, Any]:
    return create_group(group_name=body.group_name, dry_run=body.dry_run)


@app.post("/api/assign-group")
def api_assign_group(body: AssignGroupRequest) -> dict[str, Any]:
    return assign_group(
        user_principal_name=body.user_principal_name,
        group_name=body.group_name,
        dry_run=body.dry_run,
    )


@app.post("/api/check-devices")
def api_check_devices(body: DeviceLookupRequest) -> dict[str, Any]:
    return check_user_devices(user_principal_name=body.user_principal_name)


@app.post("/api/batch-joiners")
def api_batch_joiners(body: BatchRequest) -> dict[str, Any]:
    results = []
    for user in body.users:
        created = create_user(
            user_principal_name=user.user_principal_name,
            display_name=user.display_name,
            employee_id=user.employee_id,
            department=user.department,
            dry_run=body.dry_run,
        )
        group_results = []
        for group_name in user.groups:
            if body.dry_run and created.get("ok"):
                group_results.append(
                    {
                        "ok": True,
                        "dry_run": True,
                        "changed": False,
                        "message": "would add member after user create, no changes written",
                        "user_principal_name": user.user_principal_name,
                        "group_name": group_name,
                    }
                )
            else:
                group_results.append(
                    assign_group(
                        user_principal_name=user.user_principal_name,
                        group_name=group_name,
                        dry_run=body.dry_run,
                    )
                )
        results.append(
            {
                "user_principal_name": user.user_principal_name,
                "create_user": created,
                "assign_group": group_results,
            }
        )
    return {"ok": True, "dry_run": body.dry_run, "count": len(results), "results": results}
