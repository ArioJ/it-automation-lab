$rows = Import-Csv "new_hires.csv"
foreach ($row in $rows) {
    $parts = $row.name.Split(" ", 2)
    $first = $parts[0].ToLower()
    $last = $parts[1].Replace(" ", "").ToLower()
    $line = "$first.$last $first.$last@contoso.com"
    Write-Output $line
    Add-Content "hello-world\powershell-csv\hires.log" $line
}