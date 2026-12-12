import csv

with open("new_hires.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        first, last = row["name"].split(" ", 1)
        last = last.replace(" ", "")
        username = f"{first.lower()}.{last.lower()}"
        print(username, f"{username}@contoso.com")