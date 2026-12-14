What it does: calls a public practice API for user 1 and prints only the name and the email.
How to run: from the repo root, powershell -File hello-world\rest-api\get_user.ps1
What learned: Invoke-RestMethod turns JSON into fields, and you print only the fields you need.
Problem: the first call printed the whole person, including address, phone, and company.