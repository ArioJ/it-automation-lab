What it does: checks how full / is and prints WARN when disk use is over 80%.
How to run: from the repo root, in Git Bash, bash hello-world/bash-diskcheck/disk_check.sh
What learned: find the percent column, compare it with 80, and print a warning.
Problem: the first run printed a huge number because C:/Program Files/Git has spaces, so the script read free space instead of the percent.