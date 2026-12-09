"""Create a fully fictional dataset for feature testing, NEVER for real findings."""
from pathlib import Path
import pandas as pd

root = Path(__file__).parent / "data"
root.mkdir(exist_ok=True)
people = ["sv01", "sv02", "sv03", "sv04"]
files = ["src/app.py", "src/auth.py", "src/database.py", "src/report.py", "src/utils.py"]
start = pd.Timestamp("2026-09-07T09:00:00+07:00")
rows = []
for i in range(48):
    person = people[i % 4]
    # More activity in src/app.py and src/auth.py to create meaningful links
    path = files[(i // 3 + i % 4) % len(files)]
    day = i // 2
    when = start + pd.Timedelta(days=day, hours=i % 2)
    rows.append({"sha": f"DEMO-SHA-{i:04d}", "login": person,
                 "date": when.isoformat(), "file": path})
    if i % 5 == 0:
        rows.append({"sha": f"DEMO-SHA-{i:04d}", "login": person,
                     "date": when.isoformat(), "file": "src/app.py"})
reviews = []
for i in range(16):
    author = people[i % 4]
    reviewer = people[(i + 1 + (i // 4) % 2) % 4]
    when = start + pd.Timedelta(days=i * 2 + 1)
    reviews.append({"pr_id": 101 + i, "pr_author": author, "reviewer": reviewer,
                    "submitted_at": when.isoformat(), "state": ["COMMENTED", "APPROVED", "CHANGES_REQUESTED"][i % 3]})
ratings = []
for i, author in enumerate(people):
    for j, target in enumerate(people):
        if author == target:
            continue
        ratings.append({"reviewer": author, "reviewee": target,
                        "participation": 3 + (j % 3), "collaboration": 3 + ((i + j) % 3),
                        "review": 3 + ((j + 1) % 3), "timeliness": 3 + (j % 3)})
pd.DataFrame(rows).to_csv(root / "demo_commits.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(reviews).to_csv(root / "demo_reviews.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(ratings).to_csv(root / "demo_peer_ratings.csv", index=False, encoding="utf-8-sig")
print("Đã tạo dữ liệu GIẢ LẬP cho kiểm thử, không phải dữ liệu nghiên cứu thật.")
