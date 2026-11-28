# Microsoft Graph notes

## 1. Least privilege
Give a script only the permission it needs.
To list users for a report, `User.Read.All` is enough.
`Directory.ReadWrite.All` would be too much.

## 2. Admin consent
Some permissions need a Global Admin to approve them (admin consent = Yes).
`User.ReadBasic.All` doesn't, but `User.Read.All` does.

## 3. Read vs ReadWrite
A reporting script only needs `.Read`.
An onboarding script that creates users needs `User.ReadWrite.All`.

## Unattended scripts
Use an app registration in Entra ID with application permissions,
certificate authentication, and no secrets in the code.

## What I tested in Graph Explorer
- `GET /me` → 200 OK
- `GET /me?$select=displayName,jobTitle,mail`
