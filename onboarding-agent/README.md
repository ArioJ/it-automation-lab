# Onboarding / Offboarding Lab

This folder is a small IT automation lab for joiner and leaver workflows.

It can run in three ways:

1. Python scripts, with no model
2. Cursor MCP tools
3. A local workflow web app, with no model

contoso.com uses local mock files. ArioLab.onmicrosoft.com uses the Microsoft 365 trial through Microsoft Graph.

## Guardrails

- Write tools default to dry_run=True
- Group changes are limited to IT-Support and All-Employees
- Disable-user and device-lock requests go to pending.json
- A human runs approve.py to execute those requests
- Actions are written to audit.log
- Secrets stay in .env and are not committed

## Setup

From the project folder, create the virtual environment, install mcp, fastapi, and uvicorn, then copy .env.example to .env.

Fill .env locally. Do not commit it.

For the Microsoft 365 trial, add GRAPH_TENANT_ID, GRAPH_CLIENT_ID, GRAPH_CLIENT_SECRET, and GRAPH_DOMAIN=ArioLab.onmicrosoft.com.

The Entra app needs admin consent for the Graph permissions used by this lab.

## Mock data

Local files live in mock_data: ad_users.json, ad_groups.json, devices.json, jira_tickets.json, confluence_runbooks.json.

HR sample events live in events.

## Run without a model

Use the Python helpers in utils, or run a joiner batch:

python utils/run_joiner_batch.py events/joiners_batch.json

That command is a dry-run. Add --apply only when you intend to write to the tenant.

## Run the MCP server

Open this folder in Cursor from WSL, then start or reload the onboarding-agent MCP server.

The MCP config is in .cursor/mcp.json. Cursor must use the WSL window for this project.

## Run the web app

Activate the virtual environment, then start:

uvicorn endpoints.app:app --host 127.0.0.1 --port 8080

Open http://127.0.0.1:8080

The page can create a user, assign an allow-listed group, and look up devices.

Leave Apply for real unchecked for dry-run. Stop the app with Ctrl+C in the Uvicorn terminal.

Use an Ubuntu / WSL terminal. Windows PowerShell cannot activate this Linux virtual environment with source.

## Real tenant notes

- User and group creates work in the trial tenant
- Intune device lookup is read-only
- A managed device appears only after a real machine enrolls
- Graph can take a few seconds to show a newly created user or group membership
