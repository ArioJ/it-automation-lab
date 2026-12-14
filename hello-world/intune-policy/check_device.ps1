$devices = Invoke-RestMethod "http://127.0.0.1:8000/devices"
foreach ($device in $devices) {
    Write-Output "$($device.name) $($device.compliant)"
}