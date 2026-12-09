"""Lưu dữ liệu GitHub được phép nghiên cứu thành CSV (chưa chuẩn hóa)."""
from pathlib import Path
from getpass import getpass
import re
from src.github_api import GitHubReader

owner = input('Owner (tên tài khoản/tổ chức GitHub): ').strip()
repo = input('Repo (tên kho GitHub): ').strip()
if not re.fullmatch(r'[A-Za-z0-9_.-]+', owner) or not re.fullmatch(r'[A-Za-z0-9_.-]+', repo):
    raise SystemExit('Tên owner/repo chưa hợp lệ. Chỉ nhập tên, không nhập URL.')

token = getpass('GitHub token chỉ đọc (Enter nếu không có): ').strip()
print('Đang thu thập commit nhánh mặc định và PR reviews...')
commits, reviews = GitHubReader(token).collect(owner, repo)
folder = Path('data')/'real'/f'{owner}_{repo}'
folder.mkdir(parents=True, exist_ok=True)
commits.to_csv(folder/'commits.csv', index=False, encoding='utf-8-sig')
reviews.to_csv(folder/'reviews.csv', index=False, encoding='utf-8-sig')
print(f'Đã lưu dữ liệu vào: {folder.resolve()}')
print(f'Commit duy nhất quan sát được: {commits["sha"].nunique()}')
print(f'Số dòng commit-tệp: {len(commits)}')
print(f'Số sự kiện review thu được: {len(reviews)}')
print('Lưu ý: dữ liệu chưa qua bước xác minh thành viên, lọc commit và đánh giá tính đầy đủ.')
