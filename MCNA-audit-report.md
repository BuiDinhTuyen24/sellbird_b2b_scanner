# Báo cáo phiên bản trước Supabase

Báo cáo dưới đây mô tả phiên bản trước. Xem README-MCNA.md và báo cáo bàn giao mới cho kiến trúc hiện tại.

# Báo cáo kiểm tra chức năng MCNA

## Phạm vi

Đã đọc README-MCNA.md, UPSTREAM.md, docs/mcna-radar.md và toàn bộ mcna_radar. Đã xem cấu trúc Sellbird và các mô-đun pipeline, mô hình Lead, lưu trữ liên quan. Chưa đọc từng dòng toàn bộ mã Sellbird. Đã phân tích cú pháp 244 tệp Python trong mcna_radar, sellbird, harvey và tests. Việc này không xác nhận hành vi của toàn bộ Sellbird. Không thực hiện audit bảo mật.

## Luồng thực tế

Lệnh scan tìm kiếm theo topic qua Serper, tải trang, dùng từ khóa phân loại, trích email đầu tiên phù hợp và lưu SQLite. Bot thông báo Lead đang chờ, nhận thao tác duyệt hoặc từ chối. Khi duyệt, SQLite chuyển trạng thái sang sending trước khi gửi SMTP và ghi sent khi hoàn tất. Lệnh run chạy bot trong luồng riêng và quét định kỳ. MCNA dùng cơ sở dữ liệu và luồng riêng với Sellbird.

## Lỗi và thay đổi

- URL có tham số theo dõi hoặc fragment tạo Lead trùng. Đã so sánh URL sau khi bỏ fragment và các tham số utm_, gclid, fbclid. Giữ các tham số còn lại để phân biệt bài viết.
- Hai Lead khác URL nhưng cùng email có thể gửi hai lần. Đã bổ sung kiểm tra email đã trim và chuyển chữ thường trong giao dịch SQLite khi claim. Các trạng thái sending, sent và send_failed chặn lần gửi khác cho cùng email.
- Lỗi thông báo Telegram sau khi gửi có thể bị xử lý như lỗi SMTP. Đã tách hai bước để giữ trạng thái sent khi SMTP thành công.
- Từ chối lặp có thể ghi thêm hoạt động hoặc báo từ chối dù Lead đã xử lý. Đã chỉ ghi hoạt động khi trạng thái thực sự đổi.
- Không sửa mã Sellbird hoặc thay đổi bộ từ khóa phân loại.

## Kiểm thử

11 test MCNA đạt. Bao gồm phân loại, URL trùng, claim đồng thời, từ chối lặp, quét giả lập, phản hồi HTTP giả lập, duyệt lặp, lỗi gửi và nội dung email đính kèm với SMTP giả lập. Không gọi Serper, Telegram hay SMTP thật.

Lệnh đã chạy từ thư mục repository

    python -m pytest --noconftest --basetemp=../../pytest-mcna -p no:cacheprovider tests/test_mcna_radar.py tests/test_mcna_workflow.py -q

Lần chạy thông thường ban đầu bị lỗi fixture Sellbird do thiếu aiosqlite. Đã chạy lại MCNA với --noconftest. Chưa chạy toàn bộ bộ test Sellbird và chưa xác nhận hồi quy đầy đủ của upstream.

## Còn thiếu trước production

- Chống trùng theo email và URL trong cùng một cơ sở SQLite. Chưa gộp các email khác nhau của cùng doanh nghiệp hoặc URL khác nhau trỏ cùng nội dung. So sánh URL hiện đọc các URL đã lưu, cần đo hiệu năng khi dữ liệu lớn.
- SMTP không bảo đảm gửi đúng một lần khi mất kết nối sau khi máy chủ nhận thư hoặc tiến trình dừng trước khi ghi sent. Trạng thái sending và send_failed cần được đối soát thủ công trước mọi lần thử lại.
- Phân loại theo từ khóa có thể nhận nhầm bài tuyển dụng, bài quảng cáo hoặc nhu cầu không liên quan. Tên doanh nghiệp lấy từ tiêu đề và email đầu tiên trên trang có thể không thuộc bên mua. Cần dữ liệu mẫu thực tế để đánh giá.
- Chưa xác minh với tài khoản thật, portfolio chính thức hoặc môi trường Cloud. Chưa kiểm thử tải dài hạn và khôi phục sau sự cố. Cần cài đủ phụ thuộc để chạy bộ test Sellbird.
- Gói giữ nguyên cơ sở dữ liệu có sẵn từ ZIP. Hãy kiểm tra dữ liệu và trạng thái trước khi vận hành. Không bật worker với thông tin thật trước khi hoàn tất xác minh.

Không gửi email thật và không triển khai Cloud.

