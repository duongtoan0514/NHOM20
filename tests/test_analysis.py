import pandas as pd
import networkx as nx
from src.analysis import (normalize_commits, normalize_reviews, graphs_for_week,
                          undirected_metrics, quality_status, peer_summary)

MEMBERS = ["a", "b", "c", "d"]


def test_star_centralization_is_one():
    G = nx.star_graph(3)
    _, overall = undirected_metrics(G)
    assert overall["degree_centralization"] == 1


def test_full_graph_centralization_is_zero():
    G = nx.complete_graph(4)
    _, overall = undirected_metrics(G)
    assert overall["degree_centralization"] == 0


def test_coedit_two_authors_one_file_and_dedup_review():
    c = pd.DataFrame([
        {"sha": "x", "login": "a", "date": "2026-09-07T10:00:00+07:00", "file": "src/app.py"},
        {"sha": "y", "login": "b", "date": "2026-09-08T10:00:00+07:00", "file": "src/app.py"},
        {"sha": "z", "login": "c", "date": "2026-09-08T10:00:00+07:00", "file": "README.md"},
    ])
    r = pd.DataFrame([
        {"pr_id": 2, "pr_author": "a", "reviewer": "b", "submitted_at": "2026-09-08T09:00:00+07:00", "state": "COMMENTED"},
        {"pr_id": 2, "pr_author": "a", "reviewer": "b", "submitted_at": "2026-09-08T10:00:00+07:00", "state": "APPROVED"},
    ])
    G, D = graphs_for_week(normalize_commits(c, MEMBERS), normalize_reviews(r, MEMBERS),
                           MEMBERS, pd.Timestamp("2026-09-07T00:00:00+07:00"))
    assert G["a"]["b"]["weight"] == 1
    assert D["b"]["a"]["weight"] == 1
    assert G.number_of_edges() == 1


def test_under_threshold_warns():
    c = pd.DataFrame({"sha": ["a", "b"]})
    ok, _ = quality_status(["a", "b"], c)
    assert not ok
    ok, _ = quality_status(MEMBERS, c)
    assert not ok


def test_peer_filters_self_and_invalid():
    raw = pd.DataFrame([
        {"reviewer": "a", "reviewee": "a", "participation": 5, "collaboration": 5, "review": 5, "timeliness": 5},
        {"reviewer": "b", "reviewee": "a", "participation": 4, "collaboration": 4, "review": 4, "timeliness": 4},
        {"reviewer": "c", "reviewee": "a", "participation": 6, "collaboration": 4, "review": 4, "timeliness": 4},
    ])
    ans = peer_summary(raw, MEMBERS)
    assert len(ans) == 1
    assert ans.loc[0, "peer_avg"] == 4
    assert ans.loc[0, "n_raters"] == 1
