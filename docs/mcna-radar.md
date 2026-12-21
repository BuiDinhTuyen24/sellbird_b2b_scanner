# Vận hành MCNA

Xem README-MCNA.md để cài đặt, chạy migration PostgreSQL và xử lý lại email.

Mỗi URL được xét độc lập. URL bị từ chối chỉ giữ dấu vết trong SQLite trên ổ đĩa bền vững. Supabase chỉ nhận Lead khi admin duyệt. Lệnh /pending thông báo các URL còn chờ chưa có ID Telegram. Lệnh /setemail <id> <email> cập nhật email của URL còn chờ.

Nếu một lần duyệt bị gián đoạn trước khi xác nhận ghi Supabase, có thể bấm Duyệt lại. Nếu URL đã chuyển approved, dùng lệnh retry theo ID xét duyệt cho trạng thái pending hoặc failed. Trạng thái sending hoặc uncertain cần đối soát thủ công.
