import csv

DOMAIN = "contoso.com"

GROUPS = {
    "IT": ["All-Staff", "IT-Team", "IT-Admins"],
    "Marketing": ["All-Staff", "Marketing-Team"],
}

with open("new_hires.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        first, last = row["name"].split(" ", 1)
        upn = f"{first.lower()}.{last.lower()}@{DOMAIN}"
        groups = GROUPS.get(row["department"], ["All-Staff"])
        print(f"New hire:  {row['name']}")
        print(f"  UPN:     {upn}")
        print(f"  Start:   {row['start_date']}")
        print(f"  Groups:  {', '.join(groups)}")
        print()
