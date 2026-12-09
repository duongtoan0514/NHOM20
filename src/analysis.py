"""Clearly-defined weekly co-edit and pull request review graphs.

Research rule: A group with <3 members or <20 effective commits must not
receive a confident interpretation; descriptive views remain available.
"""
from collections import Counter
from itertools import combinations
import pandas as pd
import networkx as nx

TZ = "Asia/Ho_Chi_Minh"
VALID_EXTENSIONS = (
    ".py", ".java", ".kt", ".cs", ".js", ".jsx", ".ts", ".tsx",
    ".html", ".css", ".scss", ".sql", ".xml", ".php", ".go",
    ".cpp", ".c", ".h", ".hpp", ".rb", ".swift", ".dart"
)
DISALLOWED = ("node_modules/", "dist/", "build/", ".venv/", "vendor/", "target/")


def valid_file(path: str) -> bool:
    path = str(path).replace("\\", "/").strip().lower()
    return (path.endswith(VALID_EXTENSIONS)
            and not any(part in path.split("/") for part in ("node_modules", ".venv", "dist", "build", "vendor", "target")))


def normalize_commits(raw: pd.DataFrame, members: list[str]) -> pd.DataFrame:
    required = {"sha", "login", "date", "file"}
    if not required.issubset(raw.columns):
        raise ValueError(f"commits.csv cần các cột: {sorted(required)}")
    df = raw.copy()
    df["login"] = df["login"].astype(str).str.strip()
    df["file"] = df["file"].astype(str).str.strip().str.replace("\\", "/", regex=False)
    df["sha"] = df["sha"].astype(str).str.strip()
    df["date"] = pd.to_datetime(df["date"], utc=True, errors="coerce").dt.tz_convert(TZ)
    df = df.dropna(subset=["date"])
    df = df[df["login"].isin(members) & df["file"].map(valid_file) & df["sha"].ne("")]
    return df.drop_duplicates(subset=["sha", "file", "login"]).sort_values("date").reset_index(drop=True)


def normalize_reviews(raw: pd.DataFrame, members: list[str]) -> pd.DataFrame:
    required = {"pr_id", "pr_author", "reviewer", "submitted_at", "state"}
    if not required.issubset(raw.columns):
        raise ValueError(f"reviews.csv cần các cột: {sorted(required)}")
    df = raw.copy()
    for col in ["pr_author", "reviewer", "state"]:
        df[col] = df[col].astype(str).str.strip()
    df["submitted_at"] = pd.to_datetime(df["submitted_at"], utc=True, errors="coerce").dt.tz_convert(TZ)
    df = df.dropna(subset=["submitted_at"])
    df = df[df["pr_author"].isin(members) & df["reviewer"].isin(members)]
    df = df[df["reviewer"] != df["pr_author"]]
    df = df[df["state"].isin(["COMMENTED", "APPROVED", "CHANGES_REQUESTED"])]
    return df.sort_values("submitted_at").reset_index(drop=True)


def weeks_in_data(commits: pd.DataFrame, reviews: pd.DataFrame) -> list[pd.Timestamp]:
    dates = []
    if not commits.empty:
        dates.extend([commits["date"].min(), commits["date"].max()])
    if not reviews.empty:
        dates.extend([reviews["submitted_at"].min(), reviews["submitted_at"].max()])
    if not dates:
        return []
    start, end = min(dates), max(dates)
    monday = start.normalize() - pd.Timedelta(days=start.weekday())
    last_monday = end.normalize() - pd.Timedelta(days=end.weekday())
    return list(pd.date_range(start=monday, end=last_monday, freq="7D", tz=TZ))


def graphs_for_week(commits: pd.DataFrame, reviews: pd.DataFrame,
                    members: list[str], week_start: pd.Timestamp, window_days: int = 14):
    week_start = pd.Timestamp(week_start)
    week_end = week_start + pd.Timedelta(days=7)
    coedit_start = week_end - pd.Timedelta(days=window_days)
    coedit = nx.Graph()
    review = nx.DiGraph()
    coedit.add_nodes_from(members)
    review.add_nodes_from(members)

    sub = commits[(commits["date"] >= coedit_start) & (commits["date"] < week_end)]
    weights = Counter()
    for _, chunk in sub.groupby("file"):
        authors = sorted(set(chunk["login"]))
        for a, b in combinations(authors, 2):
            weights[(a, b)] += 1  # each unique file is one unit of shared editing
    for (a, b), weight in weights.items():
        coedit.add_edge(a, b, weight=weight)

    week_reviews = reviews[(reviews["submitted_at"] >= week_start) &
                           (reviews["submitted_at"] < week_end)]
    unique = week_reviews.drop_duplicates(subset=["pr_id", "reviewer", "pr_author"])
    for (reviewer, author), chunk in unique.groupby(["reviewer", "pr_author"]):
        review.add_edge(reviewer, author, weight=int(chunk["pr_id"].nunique()))
    return coedit, review


def undirected_metrics(G: nx.Graph) -> tuple[pd.DataFrame, dict]:
    n = G.number_of_nodes()
    deg = nx.degree_centrality(G) if n >= 2 else {k: 0.0 for k in G.nodes()}
    btw = nx.betweenness_centrality(G, normalized=True, weight=None)
    degree_values = dict(G.degree())
    # Freeman degree centralization (simple undirected graph, n>=3).
    center = (sum(max(degree_values.values()) - d for d in degree_values.values())
              / ((n - 1) * (n - 2))) if n >= 3 else None
    rows = [{"member": m, "degree": degree_values[m],
             "degree_centrality": round(deg[m], 4),
             "betweenness": round(btw[m], 4)} for m in sorted(G.nodes())]
    overall = {"nodes": n, "edges": G.number_of_edges(),
               "density": round(nx.density(G), 4) if n >= 2 else 0.0,
               "degree_centralization": round(center, 4) if center is not None else None}
    return pd.DataFrame(rows), overall


def review_metrics(G: nx.DiGraph) -> pd.DataFrame:
    n = G.number_of_nodes()
    ind = nx.in_degree_centrality(G) if n >= 2 else dict.fromkeys(G.nodes(), 0.0)
    outd = nx.out_degree_centrality(G) if n >= 2 else dict.fromkeys(G.nodes(), 0.0)
    betw = nx.betweenness_centrality(G, normalized=True, weight=None)
    return pd.DataFrame([{"member": m,
        "reviews_received_connections": G.in_degree(m),
        "reviews_given_connections": G.out_degree(m),
        "in_degree_centrality": round(ind[m], 4),
        "out_degree_centrality": round(outd[m], 4),
        "betweenness": round(betw[m], 4)} for m in sorted(G.nodes())])


def quality_status(members: list[str], commits: pd.DataFrame) -> tuple[bool, str]:
    effective_count = commits["sha"].nunique()
    if len(members) < 3:
        return False, "Dưới 3 thành viên: chỉ được xem mô tả, không kết luận cấu trúc cộng tác."
    if effective_count < 20:
        return False, f"Chỉ có {effective_count} commit hiệu dụng (<20): chưa đủ điều kiện diễn giải."
    return True, f"Đủ điều kiện tối thiểu: {len(members)} thành viên, {effective_count} commit hiệu dụng."


def peer_summary(raw: pd.DataFrame, members: list[str]) -> pd.DataFrame:
    fields = ["participation", "collaboration", "review", "timeliness"]
    needed = {"reviewer", "reviewee", *fields}
    if not needed.issubset(raw.columns):
        raise ValueError(f"peer_ratings.csv cần các cột: {sorted(needed)}")
    x = raw.copy()
    x = x[x["reviewer"].isin(members) & x["reviewee"].isin(members)]
    x = x[x["reviewer"] != x["reviewee"]].drop_duplicates(["reviewer", "reviewee"])
    for col in fields:
        x[col] = pd.to_numeric(x[col], errors="coerce")
    x = x.dropna(subset=fields)
    x = x[x[fields].ge(1).all(axis=1) & x[fields].le(5).all(axis=1)]
    if x.empty:
        return pd.DataFrame(columns=["member", "peer_avg", "n_raters"])
    x["score"] = x[fields].mean(axis=1)
    return (x.groupby("reviewee").agg(peer_avg=("score", "mean"), n_raters=("reviewer", "nunique"))
            .reset_index().rename(columns={"reviewee": "member"}).round(3))
