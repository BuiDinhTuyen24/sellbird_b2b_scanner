# MCNA B2B Training Demand Radar

## 1. Giới thiệu dự án

**MCNA B2B Training Demand Radar** là hệ thống tự động tìm kiếm và phát hiện các doanh nghiệp có dấu hiệu đang có nhu cầu đào tạo hoặc ứng dụng công nghệ trong hoạt động kinh doanh.

Hệ thống thu thập thông tin từ các trang web công khai, tìm kiếm những nội dung thể hiện nhu cầu liên quan đến:

- AI, ChatGPT và Generative AI.
- Microsoft Copilot và ứng dụng AI trong doanh nghiệp.
- Business Intelligence (BI), Power BI và phân tích dữ liệu.
- Power Automate và tự động hóa quy trình.
- RPA và tự động hóa nghiệp vụ.
- Data Analytics, Data Management và chuyển đổi dữ liệu.
- Đào tạo, nâng cao năng lực số và ứng dụng công nghệ cho nhân sự doanh nghiệp.

Mục tiêu cuối cùng là giúp MCNA phát hiện những doanh nghiệp có khả năng cần dịch vụ đào tạo, tư vấn hoặc triển khai giải pháp công nghệ, sau đó đưa các cơ hội tiềm năng đến nhóm quản trị để đánh giá và xử lý.

## 2. Mục tiêu sản phẩm

Hệ thống cần giải quyết bốn bài toán:

1. **Tự động tìm kiếm:** Quét các nguồn công khai để phát hiện doanh nghiệp có tín hiệu nhu cầu phù hợp.
2. **Sàng lọc Lead:** Phân tích nội dung, xác định chủ đề, trích xuất thông tin doanh nghiệp và đánh giá mức độ tiềm năng.
3. **Duyệt Lead qua Telegram:** Gửi thông tin Lead đến nhóm quản trị để người phụ trách lựa chọn Approve hoặc Reject.
4. **Lưu trữ và khai thác:** Chỉ lưu những Lead được duyệt vào Supabase để phục vụ hoạt động kinh doanh và chăm sóc khách hàng.

## 3. Luồng hoạt động tổng thể

```text
                 NGUỒN THÔNG TIN CÔNG KHAI
                              |
                              v
                     SEARCH ENGINE
                              |
                              v
                       MCNA SCANNER
                              |
                              v
                   THU THẬP NỘI DUNG URL
                              |
                              v
                    PHÂN TÍCH VÀ CHẤM ĐIỂM
                              |
                              v
                    TẠO LEAD TẠM THỜI
                              |
                              v
                    TELEGRAM ADMIN GROUP
                              |
                    +---------+---------+
                    |                   |
                    v                   v
                  APPROVE             REJECT
                    |                   |
                    v                   v
              KIỂM TRA EMAIL       LƯU TRẠNG THÁI
                    |              TRONG SQLITE
                    v
              LƯU VÀO SUPABASE
                    |
                    v
             XỬ LÝ GỬI EMAIL
             (GIAI ĐOẠN TIẾP THEO)
```

## 4. Quy tắc xử lý Lead

### 4.1. Khi Scanner tìm thấy một cơ hội

- Thu thập URL và nội dung liên quan.
- Phân tích tín hiệu nhu cầu.
- Xác định doanh nghiệp, chủ đề và thông tin liên hệ nếu có.
- Tạo Lead tạm thời.
- Gửi thông tin đến nhóm Telegram quản trị để duyệt.

### 4.2. Khi quản trị viên chọn Approve

- Kiểm tra quyền người thao tác.
- Kiểm tra trạng thái Lead và email liên hệ.
- Thực hiện quy trình duyệt.
- Lưu Lead đã duyệt vào Supabase.
- Không tạo Lead trùng khi callback được gửi lặp lại.
- Trong giai đoạn kiểm thử hiện tại, sử dụng chế độ `MCNA_EMAIL_DRY_RUN=true` để xác nhận luồng lưu dữ liệu mà chưa gửi email.

### 4.3. Khi quản trị viên chọn Reject

- Đánh dấu URL đã bị từ chối trong SQLite.
- Không tạo Lead trong Supabase.
- Không gửi email.
- Không quét lại và thông báo lại cùng URL đã bị từ chối.
- Việc từ chối một URL không đồng nghĩa từ chối toàn bộ doanh nghiệp. Những URL khác của cùng doanh nghiệp vẫn có thể được đánh giá độc lập.

### 4.4. Khi Lead chưa có email

Quản trị viên có thể bổ sung email thông qua lệnh:

`/setemail ID email@example.com`

Sau khi cập nhật email hợp lệ, có thể thực hiện lại thao tác duyệt.

## 5. Các thành phần kỹ thuật

| Thành phần | Vai trò |
|---|---|
| MCNA Scanner | Tìm kiếm và thu thập thông tin doanh nghiệp |
| Search Provider | Cung cấp kết quả tìm kiếm trên web |
| Lead Classifier | Phân tích nội dung và xác định tín hiệu nhu cầu |
| SQLite | Lưu trạng thái xử lý URL, Lead tạm và dữ liệu phục vụ vận hành |
| Telegram Bot | Gửi Lead và nhận thao tác Approve/Reject |
| Supabase | Lưu trữ Lead đã được duyệt |
| Email Service | Gửi email giới thiệu dịch vụ và portfolio trong giai đoạn triển khai tiếp theo |
| Cloud Worker | Chạy Scanner và Telegram Bot trên môi trường cloud |

### Nguyên tắc lưu trữ

- SQLite phục vụ quản lý trạng thái xử lý và chống quét trùng URL.
- Supabase là nơi lưu trữ Lead đã được duyệt.
- Lead bị Reject không được tạo thành Lead chính thức trong Supabase.
- URL là đơn vị độc lập trong quy trình đánh giá.
- Những thao tác lặp lại không được tạo thêm Lead hoặc gửi email trùng.

## 6. Trạng thái triển khai

Các trạng thái dưới đây phản ánh phạm vi công việc hiện tại, không phải xác nhận rằng toàn bộ hệ thống đã sẵn sàng vận hành chính thức.

| Hạng mục | Trạng thái |
|---|---|
| Bộ khung Scanner | Đang phát triển |
| Tìm kiếm doanh nghiệp theo chủ đề | Cần tối ưu |
| Phân tích và phân loại nhu cầu | Cần kiểm chứng chất lượng |
| Gửi Lead lên Telegram | Đã có luồng triển khai |
| Nút Approve/Reject | Cần kiểm thử thực tế |
| Approve và lưu Supabase | Đã có thử nghiệm thực tế; cần kiểm tra toàn diện |
| Reject và lưu trạng thái URL | Cần kiểm thử thực tế |
| Chống xử lý callback trùng | Cần kiểm thử |
| Gửi email kèm portfolio | Để triển khai và kiểm thử ở giai đoạn tiếp theo |
| Vận hành Cloud Worker | Cần kiểm tra môi trường triển khai |

## 7. Kế hoạch công việc trước mắt

Ba đầu việc được phân công cho ba thành viên. Mỗi người phụ trách một nhánh kiểm tra và cải thiện riêng.

### HẢI – Kiểm tra Supabase và luồng lưu Lead

**Mục tiêu:** Đảm bảo dữ liệu từ thao tác Approve được lưu chính xác và an toàn vào Supabase.

Các công việc:

- Kiểm tra kết nối giữa ứng dụng và Supabase.
- Kiểm tra RPC `mcna_approve` và dữ liệu đầu vào.
- Thực hiện thử nghiệm Approve một Lead từ Telegram.
- Xác nhận Lead được tạo trong đúng bảng Supabase.
- Kiểm tra các trường dữ liệu: doanh nghiệp, URL, chủ đề, email, nguồn và trạng thái.
- Kiểm tra trường hợp Approve cùng một Lead nhiều lần.
- Kiểm tra trường hợp Supabase lỗi hoặc phản hồi không hợp lệ.
- Đảm bảo không tạo Lead trùng khi callback được gửi lặp.

**Kết quả cần bàn giao:**

- Báo cáo kiểm thử luồng Approve → Supabase.
- Ảnh chụp hoặc bằng chứng dữ liệu thực tế trong Supabase.
- Danh sách lỗi phát hiện và cách khắc phục.
- Xác nhận các trường hợp chống trùng đã được kiểm tra.

### DŨNG – Kiểm tra Telegram Approve/Reject

**Mục tiêu:** Đảm bảo các nút thao tác trên Telegram hoạt động chính xác, không xử lý nhầm hoặc xử lý lặp.

Các công việc:

- Kiểm tra nút Approve.
- Kiểm tra nút Reject.
- Kiểm tra quyền admin.
- Kiểm tra callback khi người không có quyền thao tác.
- Kiểm tra callback bị nhấn nhiều lần.
- Kiểm tra Lead đã xử lý nhưng người dùng tiếp tục nhấn nút.
- Kiểm tra khi Approve thành công, hai nút có biến mất hay không.
- Kiểm tra khi Reject thành công, hai nút có biến mất hay không.
- Kiểm tra khi lỗi Supabase, nút có được giữ lại để xử lý tiếp hay không.
- Kiểm tra lệnh `/pending` và `/setemail`.

**Kết quả cần bàn giao:**

- Bảng kết quả kiểm thử từng thao tác.
- Ảnh chụp trạng thái Telegram sau Approve và Reject.
- Danh sách lỗi callback và lỗi giao diện.
- Xác nhận trạng thái tin nhắn được cập nhật đúng với kết quả xử lý.

### PHƯỚC – Nghiên cứu và tối ưu MCNA Topics

**Mục tiêu:** Cải thiện khả năng tìm kiếm doanh nghiệp có nhu cầu đào tạo thực tế, tăng chất lượng Lead và giảm kết quả không liên quan.

Các công việc:

- Rà soát bộ chủ đề tìm kiếm hiện tại.
- Xây dựng nhóm từ khóa theo từng dịch vụ MCNA.
- Mở rộng truy vấn tiếng Anh và tiếng Việt.
- Tập trung vào những tín hiệu cho thấy doanh nghiệp đang có nhu cầu thực tế.
- Phân biệt nhu cầu đào tạo với nội dung tin tức hoặc quảng cáo chung chung.
- Tìm kiếm các tín hiệu như:
  - Doanh nghiệp tuyển dụng vị trí liên quan AI, Data, BI hoặc Automation.
  - Doanh nghiệp triển khai hệ thống mới và cần đào tạo nhân sự.
  - Doanh nghiệp tìm đối tác đào tạo hoặc tư vấn công nghệ.
  - Doanh nghiệp đang chuyển đổi số, ứng dụng AI hoặc tự động hóa quy trình.
  - Doanh nghiệp có nhu cầu nâng cao kỹ năng dữ liệu và năng lực số.
- Thử nghiệm các truy vấn khác nhau.
- Đánh giá chất lượng kết quả theo số Lead phù hợp và tỷ lệ kết quả nhiễu.

**Kết quả cần bàn giao:**

- Bộ MCNA Topics đề xuất.
- Danh sách truy vấn tìm kiếm cho từng nhóm chủ đề.
- Một tập kết quả thử nghiệm có URL nguồn.
- Đánh giá truy vấn nào hiệu quả, truy vấn nào tạo nhiều kết quả nhiễu.
- Đề xuất bộ topics cuối cùng để tích hợp vào Scanner.

## 8. Tiêu chí hoàn thành giai đoạn hiện tại

Giai đoạn này chỉ được xem là hoàn thành khi đạt các điều kiện:

1. Approve một Lead tạo được dữ liệu chính xác trong Supabase.
2. Approve lặp lại không tạo Lead trùng.
3. Reject không tạo Lead trong Supabase.
4. Reject lưu trạng thái URL và không thông báo lại cùng URL.
5. Nút Approve/Reject hoạt động đúng với quyền admin.
6. Sau khi xử lý thành công, tin nhắn Telegram được cập nhật và hai nút thao tác biến mất.
7. Khi thao tác thất bại, hệ thống không hiển thị trạng thái thành công giả.
8. Bộ MCNA Topics mới tạo được kết quả tìm kiếm có chất lượng tốt hơn bộ cũ qua thử nghiệm thực tế.

## 9. Lệnh kiểm thử

Chạy các bài kiểm thử hiện có:

```powershell
python -m pytest --basetemp=.pytest_tmp tests/test_mcna_radar.py tests/test_mcna_workflow.py -q
```

Kết quả trước đó đã ghi nhận: `18 passed`.

Lưu ý: Kết quả test tự động không thay thế việc kiểm tra dữ liệu Supabase và thao tác thực tế trên Telegram.

## 10. Định hướng phát triển tiếp theo

Sau khi hoàn thành ba đầu việc trước mắt:

- Hoàn thiện quy trình gửi email cho Lead đã duyệt.
- Gửi email giới thiệu dịch vụ MCNA kèm portfolio PDF.
- Xây dựng cơ chế retry an toàn khi gửi email thất bại.
- Kiểm thử toàn bộ quy trình trên môi trường cloud.
- Tối ưu chất lượng Lead qua dữ liệu thực tế.
- Hoàn thiện logging, giám sát và xử lý lỗi.
- Chuẩn hóa quy trình triển khai và vận hành.

## 11. Nguyên tắc phát triển

- Không đánh đổi chất lượng Lead để lấy số lượng kết quả tìm kiếm.
- Không tạo Lead chính thức khi chưa được quản trị viên duyệt.
- Không để thao tác lặp gây trùng dữ liệu.
- Không đánh dấu thành công nếu chưa xác nhận được kết quả.
- Mọi thay đổi quan trọng cần có kiểm thử.
- Mỗi thành viên cần bàn giao kết quả và bằng chứng kiểm tra rõ ràng.

---

**MCNA B2B Training Demand Radar**  
*Phát hiện nhu cầu – Sàng lọc cơ hội – Kết nối doanh nghiệp – Phát triển khách hàng B2B.*
