$user = Invoke-RestMethod "https://jsonplaceholder.typicode.com/users/1"
Write-Output $user.name
Write-Output $user.email