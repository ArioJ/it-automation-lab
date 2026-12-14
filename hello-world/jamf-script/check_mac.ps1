$devices = Invoke-RestMethod "http://127.0.0.1:8000/devices"
$macs = $devices | Where-Object platform -eq "Mac"
if ($macs) {
    foreach ($device in $macs) {
        Write-Output "$($device.name) $($device.compliant)"
    }
} else {
    Write-Output "No Mac devices"
}