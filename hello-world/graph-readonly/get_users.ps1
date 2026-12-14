$users = Invoke-RestMethod "http://127.0.0.1:8000/users"
foreach ($user in $users) {
    Write-Output "$($user.name) $($user.enabled)"
}