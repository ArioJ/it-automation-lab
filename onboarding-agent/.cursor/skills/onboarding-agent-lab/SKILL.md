---
name: onboarding-agent-lab
description: Operate the Contoso onboarding-agent mock lab for joiner and leaver events, MCP ping_lab checks, AD users and groups, Jira tickets, Confluence runbooks, Intune/Jamf devices, dry-run helpers, and pending approvals. Use when working in the onboarding-agent project or when the user mentions ping_lab, joiner, leaver, mock AD, pending.json, or lab onboarding/offboarding.
---

# Onboarding Agent Lab

## Environment

- Work from the `onboarding-agent` project root.
- Activate the virtual environment first: `source .venv/bin/activate`
- Run helpers as `python utils/<script>.py ...`
- Mock state lives in `mock_data/`. Events live in `events/`.
- Helpers default to dry-run. Pass `--apply` only when the user asks to write changes.
- `.env.example` uses `DRY_RUN=true` and `DOMAIN=contoso.com`.

## MCP health check

When asked to ping the lab or verify MCP:

1. Call the `ping_lab` tool on the onboarding-agent MCP server.
2. Expected result: `onboarding-agent mock lab ready`
3. If the MCP server is unavailable, report that. Do not invent a substitute success message.

MCP write tools default to `dry_run=true`. Pass `dry_run=false` only when the user asks to apply.

MCP tools:
- Identity: `create_user`, `request_disable_user`
- Access: `assign_group`, `assign_licence`
- Device: `check_user_devices`, `request_device_lock`
- Ticket/Audit: `create_jira_ticket`, `link_runbook`, `log_audit`

`assign_group` allows only `IT-Support` and `All-Employees`.
`request_disable_user` and `request_device_lock` write `pending.json` only.
`create_jira_ticket` reads `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, and `JIRA_PROJECT_KEY` from `.env`. If those values are present, dry-run reports the planned Jira issue and does not create it. If they are missing, the mock `mock_data/jira_tickets.json` path is used. Never print or log `JIRA_API_TOKEN`.

## Joiner workflow

Event file: `events/joiner.json`

Copy this checklist and track progress:

```
Joiner Progress:
- [ ] Read the joiner event
- [ ] Check whether the AD user already exists
- [ ] Create the AD user if needed
- [ ] Assign allowed groups
- [ ] Create the Jira ticket
- [ ] Link the joiner runbook
- [ ] Log successful writes
```

1. `python utils/read_event.py events/joiner.json`
2. `python utils/find_ad_user.py <upn>`
3. `python utils/create_user.py` then `python utils/create_user.py --apply` if creating
4. `python utils/assign_group.py IT-Support` and `python utils/assign_group.py All-Employees`
5. `python utils/create_jira_ticket.py`
6. `python utils/link_runbook.py`
7. Log writes with `utils/log_audit.py`

Allowed groups are only `IT-Support` and `All-Employees`. `assign_group.py` denies every other group, including `Domain-Admins`.

## Leaver workflow

Event file: `events/leaver.json`

Copy this checklist and track progress:

```
Leaver Progress:
- [ ] Read the leaver event
- [ ] Find the AD user
- [ ] List assigned devices
- [ ] Request account disable
- [ ] Request device lock
- [ ] Wait for explicit approval
```

1. `python utils/read_event.py events/leaver.json`
2. `python utils/find_ad_user.py <upn>`
3. `python utils/check_user_devices.py <upn>`
4. `python utils/request_disable_user.py --apply`
5. `python utils/request_device_lock.py <device_id> --apply`
6. These writes only create `pending.json`. They do not disable the account or lock the device.
7. Run `python approve.py` only when the user explicitly asks to approve.

## Safety

- Treat disable-user and lock-device as approval-gated.
- Dry-run first unless the user asked to apply.
- After writes, report the current `mock_data/` and `pending.json` state.

## Examples

**Ping the lab**

User: Call the ping_lab tool.
Action: Call MCP `ping_lab` and return `onboarding-agent mock lab ready`.

**Joiner dry-run**

User: Onboard Ada Lovelace.
Action: Read `events/joiner.json`, then run the joiner helpers without `--apply` and report what would change.

**Leaver request**

User: Offboard Ada Lovelace.
Action: Read `events/leaver.json`, list devices, write pending disable/lock requests with `--apply`, and stop before `approve.py`.
