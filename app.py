from pathlib import Path
import os
import pandas as pd
import networkx as nx
import plotly.graph_objects as go
import streamlit as st

from src.analysis import (
    normalize_commits,
    normalize_reviews,
    weeks_in_data,
    graphs_for_week,
    undirected_metrics,
    review_metrics,
    quality_status,
    peer_summary
)
from src.github_api import GitHubReader


st.set_page_config(
    page_title="Nhóm 20 – Mạng cộng tác",
    page_icon="🔗",
    layout="wide"
)

st.title("Phân tích và trực quan hóa mạng cộng tác nhóm lập trình")
st.caption("Đồ án NCKH – Nhóm 20 | Nguyễn Bảo Dương – Nguyễn Ngọc Trâm")


def plot_network(G, directed=False):
    fig = go.Figure()
    pos = nx.spring_layout(G, seed=20, weight="weight")

    for a, b, dat in G.edges(data=True):
        x0, y0 = pos[a]
        x1, y1 = pos[b]

        if directed:
            fig.add_annotation(
                x=x1,
                y=y1,
                ax=x0,
                ay=y0,
                xref="x",
                yref="y",
                axref="x",
                ayref="y",
                arrowhead=2,
                arrowwidth=1.5 + 0.25 * dat.get("weight", 1),
                arrowcolor="#0D9488",
                showarrow=True
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=[x0, x1],
                    y=[y0, y1],
                    mode="lines",
                    line=dict(
                        color="#0D9488",
                        width=1.5 + dat.get("weight", 1)
                    ),
                    showlegend=False,
                    hoverinfo="skip"
                )
            )

    nodes = list(G.nodes())

    fig.add_trace(
        go.Scatter(
            x=[pos[n][0] for n in nodes],
            y=[pos[n][1] for n in nodes],
            mode="markers+text",
            text=nodes,
            textposition="top center",
            marker=dict(
                size=[18 + 4 * G.degree(n) for n in nodes],
                color="#2563EB"
            ),
            hovertext=[
                f"{n} | Kết nối: {G.degree(n)}"
                for n in nodes
            ],
            hoverinfo="text",
            showlegend=False
        )
    )

    fig.update_layout(
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        height=450,
        margin=dict(l=5, r=5, t=10, b=5),
        plot_bgcolor="white"
    )

    return fig


st.sidebar.header("Nguồn dữ liệu")

mode = st.sidebar.radio(
    "Chọn nguồn",
    ["Dữ liệu GIẢ LẬP", "GitHub REST API"]
)

raw_c = raw_r = raw_peer = None

if mode == "Dữ liệu GIẢ LẬP":
    st.warning(
        "DỮ LIỆU GIẢ LẬP: chỉ dùng kiểm thử và luyện demo, "
        "không dùng để kết luận nghiên cứu."
    )

    folder = Path(__file__).parent / "data"

    raw_c = pd.read_csv(folder / "demo_commits.csv")
    raw_r = pd.read_csv(folder / "demo_reviews.csv")
    raw_peer = pd.read_csv(folder / "demo_peer_ratings.csv")

else:
    owner = st.sidebar.text_input(
        "Chủ repo / owner",
        placeholder="ten-to-chuc"
    )

    repo = st.sidebar.text_input(
        "Tên repo",
        placeholder="du-an-lap-trinh"
    )

    token = st.sidebar.text_input(
        "GitHub Token (chỉ đọc, không bắt buộc cho repo công khai)",
        type="password",
        help="Không chia sẻ token và không lưu vào mã nguồn."
    )

    st.sidebar.caption(
        "API đang lấy commit thuộc nhánh mặc định; "
        "nghiên cứu đa nhánh cần bổ sung thu thập và khử trùng SHA."
    )

    if st.sidebar.button("Thu thập dữ liệu"):
        if not owner or not repo:
            st.sidebar.error("Nhập cả owner và repo.")
        else:
            try:
                with st.spinner("Đang đọc GitHub API..."):
                    c, r = GitHubReader(
                        token or os.getenv("GITHUB_TOKEN", "")
                    ).collect(owner, repo)

                st.session_state["github"] = (owner, repo, c, r)

                st.sidebar.success(
                    "Đã thu thập. Hãy chọn thành viên để phân tích."
                )

            except Exception as exc:
                st.sidebar.error(str(exc))

    old = st.session_state.get("github")

    if old and old[:2] == (owner, repo):
        raw_c, raw_r = old[2], old[3]
    else:
        st.info(
            "Nhập tên owner và repo, sau đó nhấn 'Thu thập dữ liệu'."
        )
        st.stop()


if raw_c.empty and raw_r.empty:
    st.error("Chưa có commit hoặc review để phân tích.")
    st.stop()


observed_users = sorted(
    set(raw_c["login"].dropna().astype(str))
    | set(raw_r["pr_author"].dropna().astype(str))
    | set(raw_r["reviewer"].dropna().astype(str))
)

observed_users = [
    u for u in observed_users
    if not u.endswith("[bot]")
]

roster = st.sidebar.text_area(
    "Danh sách login theo nhóm đã đồng ý (cách nhau bằng dấu phẩy)",
    help="Nếu khai báo, chỉ dùng danh sách này; có thể gồm cả thành viên chưa có hoạt động."
)

roster_users = sorted(
    set(x.strip() for x in roster.split(",") if x.strip())
)

all_users = roster_users if roster_users else observed_users

members = st.sidebar.multiselect(
    "Thành viên thuộc nhóm khảo sát",
    all_users,
    default=all_users
)

if not members:
    st.warning("Chọn ít nhất một thành viên.")
    st.stop()

st.sidebar.caption(
    "Với dữ liệu thật, phải đối chiếu danh sách tài khoản "
    "với nhóm khảo sát đã đồng ý."
)


c = normalize_commits(raw_c, members)
r = normalize_reviews(raw_r, members)

valid, notice = quality_status(members, c)

(st.success if valid else st.warning)(notice)

weeks = weeks_in_data(c, r)

if not weeks:
    st.warning(
        "Không có tuần hợp lệ. Kiểm tra định dạng ngày và các quy tắc lọc."
    )
    st.stop()


st.markdown("### Tổng quan dữ liệu khảo sát")

source_name = (
    "Dữ liệu giả lập"
    if mode == "Dữ liệu GIẢ LẬP"
    else "GitHub REST API"
)

overview_cols = st.columns(3)

overview_cols[0].metric(
    "Nguồn dữ liệu",
    source_name
)

overview_cols[1].metric(
    "Tài khoản quan sát",
    len(observed_users)
)

overview_cols[2].metric(
    "Thành viên khảo sát",
    len(members)
)

st.caption(
    f"Khoảng thời gian dữ liệu: "
    f"{min(weeks):%d/%m/%Y} – "
    f"{(max(weeks) + pd.Timedelta(days=6)):%d/%m/%Y}"
)


week = st.selectbox(
    "Tuần phân tích (thứ Hai bắt đầu)",
    weeks,
    format_func=lambda x: (
        f"{x:%d/%m/%Y} – "
        f"{(x + pd.Timedelta(days=6)):%d/%m/%Y}"
    )
)

window_days = st.selectbox(
    "Cửa sổ đồng sửa tệp (ngày)",
    [7, 14, 21],
    index=1
)

coedit, review = graphs_for_week(
    c,
    r,
    members,
    week,
    window_days
)

metrics, overall = undirected_metrics(coedit)
review_table = review_metrics(review)


cols = st.columns(4)

cols[0].metric(
    "Thành viên",
    len(members)
)

cols[1].metric(
    "Commit hiệu dụng (kỳ khảo sát)",
    c["sha"].nunique()
)

cols[2].metric(
    "Cạnh đồng sửa",
    overall["edges"]
)

cols[3].metric(
    "Mức tập trung bậc",
    (
        f"{overall['degree_centralization']:.2f}"
        if overall["degree_centralization"] is not None
        else "N/A"
    )
)


coedit_tab, review_tab, timeline_tab, peer_tab = st.tabs(
    [
        "Mạng đồng sửa",
        "Mạng review",
        "Xu hướng theo tuần",
        "Đánh giá đồng đẳng"
    ]
)


with coedit_tab:
    st.plotly_chart(
        plot_network(coedit),
        use_container_width=True,
        key="coedit_network_chart"
    )

    st.caption(
        "Cạnh không hướng: hai người cùng sửa ít nhất một tệp hợp lệ "
        "trong cửa sổ quan sát. Trọng số = số tệp chung."
    )

    st.dataframe(
        metrics,
        use_container_width=True,
        hide_index=True
    )

    st.write("Mật độ mạng:", overall["density"])


with review_tab:
    if review.number_of_edges() == 0:
        st.info(
            "Không có dữ liệu review trong tuần; "
            "không đồng nghĩa không có cộng tác."
        )

    st.plotly_chart(
        plot_network(review, directed=True),
        use_container_width=True,
        key="review_network_chart"
    )

    st.caption(
        "Mũi tên: reviewer → tác giả pull request. "
        "Trọng số = số PR phân biệt có review trong tuần."
    )

    st.dataframe(
        review_table,
        use_container_width=True,
        hide_index=True
    )


with timeline_tab:
    stats = []

    for w in weeks:
        G, D = graphs_for_week(
            c,
            r,
            members,
            w,
            window_days
        )

        _, info = undirected_metrics(G)

        count = c[
            (c["date"] >= w)
            & (c["date"] < w + pd.Timedelta(days=7))
        ]["sha"].nunique()

        stats.append({
            "week": w.strftime("%d/%m/%Y"),
            "commits": count,
            "coedit_edges": G.number_of_edges(),
            "review_edges": D.number_of_edges(),
            "centralization": info["degree_centralization"]
        })

    weekly = pd.DataFrame(stats)

    st.line_chart(
        weekly.set_index("week")[
            ["coedit_edges", "review_edges"]
        ]
    )

    st.dataframe(
        weekly,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Tải thống kê theo tuần (CSV)",
        weekly.to_csv(index=False).encode("utf-8-sig"),
        file_name="weekly_summary.csv",
        mime="text/csv"
    )


with peer_tab:
    if mode != "Dữ liệu GIẢ LẬP":
        uploaded_peer = st.file_uploader(
            "Tải lên tệp phiếu đánh giá đồng đẳng (.csv)",
            type=["csv"],
            key="peer_csv_uploader"
        )
        if uploaded_peer is not None:
            try:
                raw_peer = pd.read_csv(uploaded_peer)
            except Exception as exc:
                st.error(f"Không đọc được tệp CSV: {exc}")

    if raw_peer is None:
        st.info(
            "Chưa có phiếu đánh giá đồng đẳng. "
            "Chỉ dùng phiếu có đồng ý, không giả lập kết quả thật."
        )

    else:
        peer = peer_summary(raw_peer, members)
        joined = metrics.merge(
            peer,
            on="member",
            how="left"
        )

        st.dataframe(
            joined,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Điểm 1–5: trung bình đánh giá từ đồng đội, "
            "loại tự đánh giá. Không dùng để tự động chấm điểm."
        )

        if not peer.empty:
            st.scatter_chart(
                joined,
                x="degree_centrality",
                y="peer_avg"
            )

            st.download_button(
                "Tải bảng đối chiếu (CSV)",
                joined.to_csv(index=False).encode("utf-8-sig"),
                file_name="peer_comparison.csv",
                mime="text/csv"
            )


st.divider()

st.info(
    "Giới hạn: đồng sửa tệp chỉ phản ánh giao thoa trên mã, "
    "không chứng minh trao đổi trực tiếp. Số commit không đo chất lượng. "
    "Chỉ số mạng là tín hiệu hỗ trợ giảng viên, không thay thế đánh giá con người."
)