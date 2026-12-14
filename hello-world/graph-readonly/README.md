What it does: reads the fake user list and prints each name with enabled true or false.
How to run: start the fake API, then from the repo root run powershell -File hello-world\graph-readonly\get_users.ps1
What learned: Graph returns 401 without a sign-in, and enabled false means the person cannot sign in.
Problem: opening http://127.0.0.1:8000/ in the browser returns 404, because the user list is at /users.