# Báo cáo tích hợp Supabase cho MCNA

## Kiểm chứng trước pilot

- Migration `sql/001_mcna_supabase.sql` chạy nguyên file trên PostgreSQL cục bộ (PGlite). RPC `mcna_approve` lưu đúng các trường Lead, dùng `quote` làm `evidence` khi thiếu trường `evidence`, và đặt `email_status=pending`.
- Duyệt lại cùng URL trả cùng ID `1` và giữ dữ liệu gốc. Thêm URL khác cùng doanh nghiệp/email cho kết quả 2 Lead và 2 bản ghi `approved`. RPC từ chối email trống, ngày sai và quyền `anon`/`authenticated`.
- Chạy `python -m pytest --noconftest -p no:cacheprovider tests/test_mcna_radar.py tests/test_mcna_workflow.py -q` tại `ae58a20` đạt 20/20. Ca duyệt đồng thời cho đúng một lần hoàn tất. Ca pilot xác nhận Lead được lưu, bấm lại trả `not_pending` và SMTP không được gọi.
- `render.yaml` đã được kiểm tra bằng parser YAML và đặt `MCNA_EMAIL_DRY_RUN=true`. Approve vẫn yêu cầu email theo luồng hiện tại. Supabase và Telegram thật còn chờ lượt pilot trên môi trường test.
- Kiểm thử kết hợp với Telegram PR #4 (`c31a854`) đạt 34/34. Ca mới mô phỏng Supabase đã ghi Lead ID `101` nhưng phản hồi bị timeout. Telegram báo lỗi và giữ nút, SQLite giữ Lead chờ duyệt. Bấm lại lưu đúng một Lead, chuyển sang đã duyệt và gỡ nút. Bấm lần nữa không gọi RPC, cả ba lần đều không gọi SMTP.

### Đối chiếu từ kết quả tìm kiếm đến bản ghi PostgreSQL

Đã chạy riêng kịch bản này trên nhánh Hải (`ae58a20`) và khi dùng thêm mã Telegram của Dũng (`c31a854`). Serper, nội dung trang và kết nối Telegram được giả lập. HTTPX chuyển payload của ứng dụng đến hàm SQL `mcna_approve` chạy bằng quyền `service_role` trên PGlite. Chưa kiểm tra kết nối PostgREST trên Supabase.

| Thao tác | Kết quả quan sát ở cả hai lượt |
| --- | --- |
| Hai truy vấn trả cùng URL có UTM và fragment | Hàng đợi nhận 1 Lead tại `https://example.vn/job` |
| Duyệt lần đầu, giả lập mất phản hồi sau khi ghi | PostgreSQL có 1 Lead ID `1` và 1 hoạt động `approved`. SQLite vẫn `pending` |
| Bấm duyệt lại rồi bấm thêm lần nữa | RPC trả cùng ID khi thử lại. SQLite chuyển sang `approved`. Lần bấm thứ ba không gọi RPC |
| Mở lại hàng đợi và quét lại | 0 Lead mới. Không gọi SMTP trong toàn bộ kịch bản |

Đã đối chiếu `url`, `company`, `domain`, `title`, `snippet`, `quote` → `evidence`, `topic` (ChatGPT), `score` (99), `contact_email` và `detected_at`. Trạng thái email vẫn là `pending`.

### Cần xác nhận trên môi trường test

Dùng bot và nhóm test với `MCNA_EMAIL_DRY_RUN=true`. Sau khi duyệt một URL thử nghiệm và bấm lại, thay URL mẫu bằng URL đã chuẩn hóa trong truy vấn dưới đây. Kỳ vọng đúng 1 dòng, `approvals = 1`, `email_status = 'pending'` và `sent_at` trống. Đối chiếu ID, thời điểm duyệt và trạng thái nút trên Telegram. Che thông tin liên hệ khi chia sẻ bằng chứng.

```sql
select l.id, l.topic, l.score, l.approved_at, l.email_status, l.sent_at,
       (select count(*) from public.mcna_activities a
        where a.lead_id = l.id and a.kind = 'approved') as approvals
from public.mcna_leads l
where l.url = 'https://example.vn/job';
```

---

Các mục bên dưới ghi lại kết quả của lượt bàn giao trước.

## Kết quả

Đã tích hợp luồng xét duyệt theo từng URL vào bản ZIP đã bàn giao trước. Mã Sellbird gốc được giữ nguyên. Chưa triển khai Cloud, chưa chạy migration trên PostgreSQL thật, chưa gọi API hoặc gửi email thật.

## Các tệp thay đổi

- mcna_radar/review_queue.py — hàng đợi SQLite bền vững, URL duy nhất, trạng thái và xóa payload sau khi xét duyệt.
- mcna_radar/supabase_store.py — gọi RPC Supabase bằng cấu hình môi trường.
- mcna_radar/workflow.py — phối hợp duyệt, lưu, claim gửi, cập nhật kết quả và retry.
- mcna_radar/config.py — đọc SUPABASE_URL và SUPABASE_SERVICE_ROLE_KEY.
- mcna_radar/scanner.py — bỏ qua URL đã có dấu vết trước khi tải trang.
- mcna_radar/telegram.py — dùng quy trình duyệt mới và giữ nút duyệt/từ chối.
- mcna_radar/__main__.py — dùng hàng đợi mới, thêm lệnh retry.
- sql/001_mcna_supabase.sql — schema, unique URL và các RPC.
- tests/test_mcna_workflow.py — kiểm thử luồng mới bằng dịch vụ giả lập.
- .env.example, render.yaml, .dockerignore — bổ sung cấu hình và mã MCNA vào build context.
- README-MCNA.md, docs/mcna-radar.md — hướng dẫn vận hành. MCNA-audit-report.md được đánh dấu là báo cáo phiên bản trước.

## Migration

Chạy sql/001_mcna_supabase.sql trong Supabase trước khi vận hành. Migration tạo mcna_leads, mcna_activities và các hàm mcna_approve, mcna_get, mcna_claim, mcna_finish. Duyệt dùng INSERT ON CONFLICT theo URL. Claim cập nhật trạng thái có điều kiện trong PostgreSQL. Ghi trạng thái và hoạt động diễn ra trong cùng giao dịch RPC.

URL được chuẩn hóa tại ứng dụng bằng cách bỏ fragment và tham số theo dõi utm_, gclid, fbclid. Ràng buộc UNIQUE trong PostgreSQL áp dụng cho giá trị URL đã chuẩn hóa được gửi vào. Một doanh nghiệp hoặc email có thể được duyệt cho nhiều URL.

## Kiểm thử

18 test đạt với SQLite tạm và HTTP/SMTP giả lập. Có kiểm tra URL trùng, từ chối và khởi động lại, URL mới cùng doanh nghiệp, duyệt đồng thời, lỗi SMTP và retry, mất phản hồi khi ghi Lead, lỗi cập nhật sau gửi, tích hợp callback Telegram và import dấu vết cũ.

Lệnh đã chạy

    python -m pytest --noconftest -p no:cacheprovider tests/test_mcna_radar.py tests/test_mcna_workflow.py -q

Môi trường kiểm thử dùng --basetemp trong thư mục làm việc. Chưa chạy toàn bộ bộ test Sellbird.

## Giới hạn

- Chưa thực thi SQL trên PostgreSQL/Supabase thật. Test RPC dùng HTTP giả lập và mô phỏng hành vi giao dịch, chưa xác nhận hành vi SQL trên máy chủ.
- SQLite cần ổ đĩa bền vững và một worker. Khởi động lại với cùng ổ đĩa giữ dấu vết từ chối. Mất ổ đĩa sẽ mất dấu vết.
- SMTP có thể đã nhận thư khi kết nối mất. Trạng thái sending hoặc uncertain cần đối soát thủ công và không được retry tự động. Lệnh retry chỉ claim pending hoặc failed, và có thể gửi email thật khi người vận hành gọi.
- Dữ liệu cũ được nhập dấu vết khi mở hàng đợi lần đầu. Lịch sử gửi cũ không tự chuyển lên Supabase. Cần đối soát riêng trước khi sử dụng dữ liệu cũ.
- Xóa payload là xóa ở mức bản ghi. Bản sao lưu và trang SQLite đã giải phóng cần được quản lý theo chính sách lưu trữ.
- Chưa kiểm thử portfolio chính thức, kết nối dịch vụ thật, Docker build hoặc triển khai Cloud.
