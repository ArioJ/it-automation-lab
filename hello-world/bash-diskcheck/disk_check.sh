used=$(df / | awk 'NR==2 {for (i=1;i<=NF;i++) if ($i ~ /%$/) print $i}' | tr -d '%')
echo "Disk use: ${used}%"
if [ "$used" -gt 80 ]; then
  echo "WARN"
fi