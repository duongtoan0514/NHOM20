import requests
import pandas as pd

BASE = "https://api.github.com"


class GitHubReader:
    def __init__(self, token=""):
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "User-Agent": "student-research-network-analytics",
            "X-GitHub-Api-Version": "2022-11-28"
        })
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    def _get(self, url, params=None):
        resp = self.session.get(url, params=params, timeout=35)

        if resp.status_code in (401, 403, 429):
            try:
                detail = resp.json().get("message", resp.text)
            except ValueError:
                detail = resp.text

            remaining = resp.headers.get("X-RateLimit-Remaining", "unknown")
            reset = resp.headers.get("X-RateLimit-Reset", "unknown")

            raise RuntimeError(
                f"GitHub API HTTP {resp.status_code}: {detail}\n"
                f"Rate limit remaining: {remaining}\n"
                f"Rate limit reset: {reset}"
            )

        resp.raise_for_status()
        return resp

    def _list(self, endpoint, params=None):
        url = f"{BASE}{endpoint}"
        data = []

        while url:
            response = self._get(url, params=params)
            batch = response.json()

            if not isinstance(batch, list):
                raise ValueError("GitHub API did not return a list")

            data.extend(batch)
            url = response.links.get("next", {}).get("url")
            params = None

        return data

    def _commit_files(self, owner, repo, sha):
        url = f"{BASE}/repos/{owner}/{repo}/commits/{sha}"
        files = []

        response = self._get(url, params={"per_page": 100})
        payload = response.json()
        files.extend(payload.get("files", []))

        return files

    def collect(self, owner, repo):
        commit_list = self._list(
            f"/repos/{owner}/{repo}/commits",
            {"per_page": 100}
        )[:150]

        commits = []
        seen = set()

        for item in commit_list:
            sha = item.get("sha")

            if not sha or sha in seen:
                continue

            seen.add(sha)

            if len(item.get("parents", [])) > 1:
                continue

            login = (item.get("author") or {}).get("login")

            if not login or login.endswith("[bot]"):
                continue

            dt = ((item.get("commit") or {}).get("committer") or {}).get("date")

            if not dt:
                continue

            for f in self._commit_files(owner, repo, sha):
                if f.get("filename"):
                    commits.append({
                        "sha": sha,
                        "login": login,
                        "date": dt,
                        "file": f["filename"]
                    })

        pulls = self._list(
            f"/repos/{owner}/{repo}/pulls",
            {"state": "all", "per_page": 100}
        )

        reviews = []

        for pr in pulls:
            author = (pr.get("user") or {}).get("login")

            if not author:
                continue

            review_list = self._list(
                f"/repos/{owner}/{repo}/pulls/{pr['number']}/reviews",
                {"per_page": 100}
            )

            for rev in review_list:
                user = (rev.get("user") or {}).get("login")

                if user and rev.get("submitted_at"):
                    reviews.append({
                        "pr_id": pr["number"],
                        "pr_author": author,
                        "reviewer": user,
                        "submitted_at": rev["submitted_at"],
                        "state": rev.get("state")
                    })

        return (
            pd.DataFrame(
                commits,
                columns=["sha", "login", "date", "file"]
            ),
            pd.DataFrame(
                reviews,
                columns=[
                    "pr_id", "pr_author", "reviewer",
                    "submitted_at", "state"
                ]
            )
        )
