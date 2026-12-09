# NHÓM 20 – ĐỀ TÀI 16
**Phân tích và trực quan hóa mạng cộng tác của nhóm dự án lập trình**

Thành viên: Nguyễn Bảo Dương, Nguyễn Ngọc Trâm.

## 1. Điều kiện
Windows 10/11, Python 3.11 trở lên (đề xuất Python 3.11 hoặc 3.12), VS Code, trình duyệt và kết nối Internet khi lấy GitHub.

## 2. Cài đặt trên Windows (PowerShell)
```powershell
cd D:\NCKH_NHOM20
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python generate_demo.py
python -m pytest -q
python -m streamlit run app.py
```
Nếu Windows không có `py -3.11`, dùng `python -m venv .venv` sau khi kiểm tra `python --version`.
Nếu PowerShell từ chối kích hoạt venv, mở Command Prompt và dùng `.venv\Scripts\activate.bat` (không cần thay chính sách bảo mật máy).

## 3. Dữ liệu GIẢ LẬP
- `data/demo_commits.csv`: một dòng cho mỗi tệp được sửa bởi một commit; cột sha, login, date, file.
- `data/demo_reviews.csv`: một dòng cho mỗi review; cột pr_id, pr_author, reviewer, submitted_at, state.
- `data/demo_peer_ratings.csv`: mỗi người đánh giá các đồng đội 1–5 theo 4 tiêu chí.

**CẢNH BÁO: mọi số liệu này được sinh giả lập để kiểm thử, KHÔNG được trình bày là kết quả thực nghiệm khoa học.**

## 4. Dữ liệu THẬT
Chọn 'GitHub REST API', nhập tên tài khoản/tổ chức sở hữu kho (owner) và tên repository (repo), nhấn 'Thu thập dữ liệu'. Điền danh sách GitHub login từ nhóm đã đồng ý tham gia vào ô roster (cách nhau bằng dấu phẩy), kể cả người không có hoạt động. Nếu để trống, hệ thống chỉ suy ra người đã xuất hiện trong lịch sử và có thể bỏ sót người không hoạt động. Phải đối chiếu roster thật trước khi diễn giải.

Công cụ đang lấy commit ở **nhánh mặc định** và review của các pull request. Khi dự án cần nghiên cứu nhiều nhánh, phải bổ sung việc duyệt tất cả nhánh, loại trùng SHA và ghi phạm vi dữ liệu. Với repo nhiều commit, nên sử dụng GitHub token **chỉ đọc** cho `Contents` và `Pull requests`, nhưng tuyệt đối không ghi vào mã nguồn hoặc ảnh báo cáo. Dữ liệu cá nhân và nội dung nhận xét phải được bảo vệ.

Tối thiểu 3 thành viên được xác thực và 20 commit hiệu dụng cho kỳ khảo sát mới diễn giải mức tập trung. Tuần ít hoạt động vẫn có thể xem số liệu với cảnh báo.

## 5. Định nghĩa nghiên cứu
- Cửa sổ đồng sửa: 14 ngày kết thúc cuối tuần, thử độ nhạy 7 và 21 ngày.
- Mạng đồng sửa: cạnh vô hướng giữa hai người cùng sửa một tệp mã hợp lệ trong cửa sổ; trọng số = số tệp phân biệt.
- Mạng review: cạnh có hướng reviewer → tác giả pull request, trọng số = số PR phân biệt được reviewer đánh giá trong tuần, bỏ self-review, gộp review lặp trên cùng PR.
- Độ trung tâm bậc: `degree(v)/(n-1)`; độ trung gian: NetworkX betweenness (không trọng số).
- Mật độ: `2m/(n(n-1))` với mạng đơn vô hướng.
- Mức tập trung bậc Freeman: `sum(max(degree)-degree(v))/((n-1)*(n-2))` với n>=3, đồ thị đơn vô hướng.
- Với mạng có hướng, xem bậc vào/bậc ra; không dùng công thức Freeman vô hướng.
- Đánh giá đồng đẳng: thang 1–5, bỏ tự đánh giá, tính trung bình theo người được đánh giá; không tự động chấm điểm.

## 6. Cấu trúc thư mục
```text
Nhom20_DeTai16_Source/
  app.py                    giao diện Streamlit
  src/analysis.py           các mạng và chỉ số
  src/github_api.py         thu thập GitHub REST API (read-only)
  generate_demo.py          tạo dữ liệu GIẢ LẬP
  data/demo_*.csv           dữ liệu GIẢ LẬP
  tests/test_analysis.py    kiểm thử tính toán
  output/                   kết quả xuất CSV, minh chứng
  requirements.txt
```

## 7. Giới hạn phải ghi trong báo cáo
1. Đồng sửa cùng tệp chỉ là proxy cho giao thoa công việc, chưa chứng minh có trao đổi trực tiếp.
2. Số commit không đo chất lượng công việc; PR review có thể thiếu nếu nhóm không dùng quy trình review.
3. API có thể giới hạn dữ liệu vì quyền truy cập, nhánh, tệp bị đổi tên, tác giả chưa ánh xạ hoặc lịch sử bị viết lại.
4. Một hệ thống do hai sinh viên nghiên cứu không có nghĩa dữ liệu khảo sát chỉ gồm hai người.
5. Chỉ sử dụng dữ liệu nhóm đã cho phép, không đưa đánh giá cá nhân lên Internet.

## 8. Tài liệu chính thức
- https://docs.github.com/en/rest/commits/commits
- https://docs.github.com/en/rest/pulls/pulls
- https://docs.github.com/en/rest/pulls/reviews
- https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api
- https://networkx.org/documentation/stable/reference/algorithms/centrality.html
- https://docs.streamlit.io/get-started/installation/command-line
