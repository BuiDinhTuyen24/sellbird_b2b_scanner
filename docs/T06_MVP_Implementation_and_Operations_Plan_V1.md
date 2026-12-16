# T06 – KẾ HOẠCH TRIỂN KHAI VÀ VẬN HÀNH MVP

**Mã tài liệu:** T06  
**Phiên bản:** V1.0  
**Trạng thái:** Hoàn thành bản dự thảo của PIC – Chờ nhóm rà soát  
**Dự án:** Sellbird B2B Training Demand Radar  
**Người phụ trách:** Tuyển – Phụ trách sản phẩm và nghiệp vụ  
**Tài liệu liên quan:** T01, T02, T03, T04, T05.

---

## 1. Mục đích

T06 xác định kế hoạch triển khai hệ thống Sellbird B2B Training Demand Radar từ thiết kế đến khi hoàn thành MVP và đưa vào vận hành thử nghiệm.

Tài liệu này nhằm:

- Chuyển kiến trúc hệ thống tại T02 thành các hạng mục triển khai cụ thể.
- Phân công trách nhiệm rõ ràng cho bốn thành viên.
- Xác định thứ tự triển khai và các mốc phụ thuộc.
- Quy định cách kiểm thử và đánh giá chất lượng.
- Xác định điều kiện nghiệm thu MVP.
- Xây dựng phương án vận hành, theo dõi lỗi và bảo trì.
- Tạo cơ sở đánh giá chi phí và đề xuất phương án vận hành sau giai đoạn MVP.

T06 không thay thế các quyết định nghiệp vụ tại T01, T03, T04 và T05. Mọi thay đổi trong quá trình triển khai phải được đối chiếu với các tài liệu này.

## 2. Phạm vi triển khai MVP

### 2.1. Các chức năng thuộc MVP

| Hạng mục | Nội dung |
|---|---|
| Company Discovery | Tìm kiếm doanh nghiệp tiềm năng thông qua nhà cung cấp tìm kiếm |
| Company Verification | Xác minh doanh nghiệp và website chính thức tại Việt Nam |
| Website Crawling | Thu thập nội dung công khai từ website chính thức |
| Content Processing | Làm sạch, chuẩn hóa và trích xuất nội dung |
| Demand Detection | Phát hiện tín hiệu nhu cầu đào tạo Data, AI và các chủ đề được phê duyệt |
| Classification | Phân loại ý định, trạng thái, vai trò và mức độ nhu cầu theo T03 |
| Scoring | Chấm điểm và xếp thứ tự ưu tiên theo T05 |
| Deduplication | Phát hiện và xử lý dữ liệu trùng lặp |
| Data Persistence | Lưu doanh nghiệp, tín hiệu, bằng chứng và kết quả xử lý vào Supabase |
| Orchestration | Điều phối các bước xử lý và quản lý lỗi |
| Scheduling | Tự động chạy theo lịch bằng GitHub Actions |
| Monitoring | Theo dõi trạng thái chạy, lỗi và chất lượng dữ liệu |

### 2.2. Những hạng mục chưa thuộc MVP

Các chức năng sau chưa được triển khai trong phạm vi MVP:

- Dashboard trực quan.
- Gửi thông báo qua Telegram.
- MCP Server và tích hợp với AI Assistant.
- CRM và quản lý quy trình bán hàng.
- Tìm kiếm thông tin liên hệ cá nhân.
- Gửi email hoặc tiếp cận doanh nghiệp tự động.
- Thu thập nội dung từ Facebook, LinkedIn và các nền tảng mạng xã hội.
- Xây dựng hệ thống phân tích thị trường nâng cao.

Các hạng mục này chỉ được xem xét sau khi MVP chứng minh được khả năng phát hiện nhu cầu đào tạo có chất lượng.

**Các quyết định đã chốt tại T02 (Tuyển):** Search dùng Serper API qua adapter; Supabase project riêng trên Free Plan; crawler xử lý HTML tĩnh, trang cần JavaScript rendering bỏ qua với `js_rendered_skipped`; PDF/DOCX chỉ lưu URL và metadata. Tuyển đã xác nhận tạo GitHub Secrets cho Serper/Supabase; việc có secrets không thay thế kiểm thử kết nối, persistence hoặc workflow.

## 3. Nguyên tắc triển khai

1. **Triển khai theo từng giai đoạn:** Không xây dựng toàn bộ hệ thống cùng lúc khi các thành phần nền tảng chưa ổn định.
2. **Ưu tiên chức năng cốt lõi:** Tập trung vào phát hiện đúng nhu cầu đào tạo thay vì mở rộng quá nhiều tính năng.
3. **Tái sử dụng có chọn lọc:** Tận dụng các thành phần phù hợp từ repository Sellbird hiện có, không mặc định toàn bộ hệ thống cũ đã đáp ứng yêu cầu mới.
4. **Tách biệt dữ liệu:** Sellbird sử dụng dự án Supabase riêng, không dùng chung cơ sở dữ liệu MCNA Radar Leads.
5. **Ưu tiên giải pháp chi phí thấp:** Sử dụng Supabase Free cho MVP và đánh giá chi phí dịch vụ trả phí trước khi đề xuất mở rộng.
6. **AI theo hướng kết hợp:** Sử dụng quy tắc cố định cho các bước có thể xác định rõ; chỉ dùng AI API cho những tác vụ thực sự cần hiểu ngữ cảnh.
7. **Có thể kiểm tra và truy xuất:** Mọi tín hiệu phải có bằng chứng, nguồn và lịch sử xử lý.
8. **Không tự động tiếp cận khách hàng:** MVP chỉ phát hiện và lưu trữ tín hiệu, không thực hiện hoạt động bán hàng.

## 4. Các giai đoạn triển khai

### Giai đoạn 0 – Hoàn thiện tài liệu và thống nhất thiết kế

**Mục tiêu:** Hoàn thiện cơ sở nghiệp vụ và kỹ thuật trước khi triển khai hệ thống.

Công việc:

- [ ] Hoàn thiện và xác nhận T01 – Phạm vi dự án.
- [ ] Hoàn thiện và xác nhận T02 – Kiến trúc hệ thống.
- [ ] Hoàn thiện và xác nhận T03 – Phân loại nhu cầu.
- [ ] Hoàn thiện và xác nhận T04 – Chủ đề và quy tắc loại trừ.
- [ ] Hoàn thiện và xác nhận T05 – Khung chấm điểm.
- [ ] Hoàn thiện và xác nhận T06 – Kế hoạch triển khai.
- [ ] Thống nhất các quyết định còn mở.
- [ ] Xác nhận phạm vi MVP trước khi bắt đầu triển khai chính thức.

**Điều kiện hoàn thành:** Nhóm thống nhất tài liệu thiết kế và không còn mâu thuẫn lớn giữa các tài liệu.

### Giai đoạn 1 – Discovery và nền tảng dữ liệu

**Mục tiêu:** Xây dựng khả năng tìm kiếm doanh nghiệp và lưu trữ dữ liệu.

Công việc:

- [ ] Kiểm tra và lựa chọn nhà cung cấp tìm kiếm phù hợp.
- [ ] Xây dựng bộ truy vấn tìm kiếm doanh nghiệp tại Việt Nam.
- [ ] Thu thập tên doanh nghiệp và tên miền ứng viên.
- [ ] Chuẩn hóa tên doanh nghiệp và tên miền.
- [ ] Xác minh website chính thức.
- [ ] Xây dựng cấu trúc bảng và quan hệ dữ liệu trong Supabase.
- [ ] Xây dựng cơ chế lưu dữ liệu và cập nhật dữ liệu.
- [ ] Kiểm thử khả năng xử lý doanh nghiệp trùng lặp.

**Đầu ra:**

- Danh sách doanh nghiệp được phát hiện.
- Danh sách website đã xác minh.
- Cơ sở dữ liệu doanh nghiệp ban đầu.
- Cơ chế lưu trữ và cập nhật dữ liệu.

**Điều kiện hoàn thành:** Có thể tìm kiếm, xác minh và lưu doanh nghiệp vào Supabase một cách nhất quán.

### Giai đoạn 2 – Website Crawling và Content Processing

**Mục tiêu:** Thu thập nội dung công khai từ website chính thức của doanh nghiệp.

Công việc:

- [ ] Kiểm tra khả năng tái sử dụng crawler hiện có.
- [ ] Xây dựng quy trình kiểm tra robots.txt.
- [ ] Thu thập sitemap.xml khi có.
- [ ] Xác định các trang nội dung cần ưu tiên.
- [ ] Thu thập nội dung từ các trang phù hợp.
- [ ] Trích xuất tiêu đề và nội dung chính.
- [ ] Trích xuất ngày đăng nếu có.
- [ ] Làm sạch và chuẩn hóa nội dung.
- [ ] Lưu URL nguồn và thông tin truy xuất.
- [ ] Xử lý lỗi truy cập, timeout và giới hạn thu thập.

Những nhóm trang cần ưu tiên:

- Giới thiệu doanh nghiệp.
- Tin tức và bài viết.
- Tuyển dụng.
- Đào tạo và học viện nội bộ.
- Hội thảo và sự kiện.
- Hợp tác và phát triển đối tác.

**Đầu ra:**

- Nội dung website đã thu thập.
- Dữ liệu nội dung đã chuẩn hóa.
- Thông tin nguồn và bằng chứng có thể truy xuất.

**Điều kiện hoàn thành:** Crawler thu thập được nội dung hợp lệ, không vượt phạm vi website công khai và bảo đảm khả năng truy xuất nguồn.

### Giai đoạn 3 – Demand Detection và Classification

**Mục tiêu:** Xác định nội dung nào thực sự thể hiện nhu cầu đào tạo của doanh nghiệp.

Công việc:

- [ ] Xây dựng bộ quy tắc nhận diện từ khóa và ngữ cảnh.
- [ ] Ánh xạ nội dung với taxonomy tại T03.
- [ ] Ánh xạ chủ đề với danh sách được phê duyệt tại T04.
- [ ] Phân loại intent.
- [ ] Phân loại demand status.
- [ ] Xác định business role.
- [ ] Xác định demand qualification.
- [ ] Trích xuất bằng chứng cụ thể.
- [ ] Kiểm tra tính nhất quán giữa kết quả phân loại và bằng chứng.
- [ ] Xử lý các trường hợp không đủ thông tin.

**Định hướng kết hợp quy tắc và AI:**

- Quy tắc cố định: lọc nội dung không liên quan, nhận diện mẫu rõ ràng và kiểm tra điều kiện bắt buộc.
- AI API (nếu được phê duyệt và chứng minh cần thiết): hỗ trợ hiểu ngữ cảnh, phân loại các trường hợp phức tạp và trích xuất thông tin có cấu trúc.
- Kiểm tra sau phân loại: xác minh bằng chứng phải thực sự tồn tại trong nội dung nguồn.

**Đầu ra:**

- Danh sách tín hiệu nhu cầu.
- Nhãn phân loại theo T03.
- Chủ đề theo T04.
- Bằng chứng và đường dẫn nguồn.

**Điều kiện hoàn thành:** Hệ thống phân biệt được nhu cầu đào tạo bên ngoài, nhu cầu nội bộ, tín hiệu gián tiếp và nội dung không liên quan.

**Trình tự triển khai Detection đề xuất (Hải):**

1. Khóa baseline nhãn và các ca đã rõ tại T03/T04, ghi riêng các ca `[!]` chờ Tuyển chốt; chuẩn bị mẫu nguồn và nhãn review H02.
2. Xây baseline Rules, validator cho JSON theo T02, kiểm chứng evidence/offsets và kết quả theo chunk. Dùng `ProcessedPage.chunks` hiện có với baseline 4.000 ký tự × 10 chunks; không tự biến phần chưa đọc thành negative.
3. Tích hợp `detection_output`, `processing_status`, `demand_status`, phiên bản và cổng review; kiểm thử trước bằng fixture/callback giả lập, không cần gọi AI trả phí để chứng minh contract hoạt động.
4. Nếu model/provider và ngân sách được phê duyệt, thử Hybrid trên cùng tập đánh giá độc lập; kiểm tra giới hạn token/usage thay vì coi giới hạn ký tự là token budget.
5. Báo cáo lỗi từng chiều nhãn, topic, evidence và confidence; Tuyển review dữ liệu thực nghiệm rồi chốt threshold/tiêu chí nghiệm thu trước khi phát hành tự động các kết quả đủ điều kiện.

**Phụ thuộc:** Có thể chuẩn bị Rules, validator và mẫu theo phần đã rõ trong khi PIC xử lý các ca mở. Các ca chưa chốt không dùng làm nhãn chuẩn hoặc rule production; chưa đánh dấu giai đoạn hoàn thành chỉ vì đã có contract trong T02.

### Giai đoạn 4 – Scoring và Deduplication

**Mục tiêu:** Chấm điểm và xác định mức ưu tiên cho từng tín hiệu.

Công việc:

- [ ] Triển khai các tiêu chí chấm điểm theo T05.
- [ ] Tính điểm mức độ rõ ràng của nhu cầu.
- [ ] Tính điểm phù hợp chủ đề.
- [ ] Tính điểm chất lượng bằng chứng.
- [ ] Tính điểm tính mới.
- [ ] Tính điểm phù hợp doanh nghiệp.
- [ ] Tính tổng điểm và mức ưu tiên.
- [ ] Áp dụng các điều kiện loại trừ.
- [ ] Xử lý tín hiệu trùng lặp.
- [ ] Lưu giải thích điểm số và phiên bản quy tắc.

**Đầu ra:**

- Tín hiệu đã được chấm điểm.
- Mức ưu tiên của từng tín hiệu.
- Lý do chấm điểm và loại trừ.
- Dữ liệu đã xử lý trùng lặp.

**Điều kiện hoàn thành:** Có thể truy xuất điểm thành phần, tổng điểm và lý do của từng tín hiệu.

### Giai đoạn 5 – Orchestration và tự động hóa

**Mục tiêu:** Kết nối các thành phần thành một quy trình xử lý hoàn chỉnh.

Công việc:

- [ ] Xây dựng luồng chạy từ Discovery đến lưu kết quả.
- [ ] Tích hợp các module vào pipeline.
- [ ] Xây dựng cơ chế checkpoint.
- [ ] Xử lý retry khi có lỗi tạm thời.
- [ ] Đảm bảo chạy lại không tạo dữ liệu trùng.
- [ ] Lưu lịch sử các lần chạy.
- [ ] Cấu hình GitHub Actions.
- [ ] Cấu hình biến môi trường và secrets.
- [ ] Thiết lập chạy thủ công.
- [ ] Thiết lập lịch chạy tự động sau khi được thống nhất.
- [ ] Kiểm tra khả năng phục hồi khi pipeline bị gián đoạn.

**Đầu ra:**

- Pipeline hoạt động xuyên suốt.
- Quy trình chạy tự động.
- Cơ chế lưu trạng thái và xử lý lỗi.

**Điều kiện hoàn thành:** Có thể chạy toàn bộ quy trình từ đầu đến cuối bằng thao tác thủ công và lịch tự động.

### Giai đoạn 6 – Kiểm thử và nghiệm thu MVP

**Mục tiêu:** Xác nhận hệ thống đáp ứng yêu cầu nghiệp vụ và kỹ thuật.

Công việc:

- [ ] Kiểm thử từng module.
- [ ] Kiểm thử tích hợp toàn bộ pipeline.
- [ ] Kiểm thử các trường hợp doanh nghiệp trùng lặp.
- [ ] Kiểm thử nội dung không liên quan.
- [ ] Kiểm thử các loại nhu cầu khác nhau.
- [ ] Kiểm thử tín hiệu có ngày đăng và không có ngày đăng.
- [ ] Kiểm thử website không truy cập được.
- [ ] Kiểm thử lỗi API và lỗi kết nối Supabase.
- [ ] Kiểm thử chạy lại pipeline.
- [ ] Kiểm tra bằng chứng và URL nguồn.
- [ ] Đánh giá kết quả trên tập dữ liệu kiểm tra thủ công.
- [ ] Ghi nhận lỗi và xử lý các lỗi nghiêm trọng.

**Đầu ra:**

- Kết quả kiểm thử.
- Danh sách lỗi và tình trạng xử lý.
- Báo cáo chất lượng dữ liệu.
- Kết quả nghiệm thu MVP.

### Giai đoạn 7 – Chạy thử và đánh giá vận hành

**Mục tiêu:** Đưa MVP vào chạy thử với dữ liệu thực tế có kiểm soát.

Công việc:

- [ ] Chọn tập doanh nghiệp thử nghiệm ban đầu.
- [ ] Thực hiện một số lần chạy thực tế.
- [ ] Theo dõi tỷ lệ website truy cập thành công.
- [ ] Theo dõi số lượng nội dung thu thập được.
- [ ] Theo dõi số tín hiệu được phát hiện.
- [ ] Kiểm tra thủ công các tín hiệu ưu tiên cao.
- [ ] Đánh giá tỷ lệ tín hiệu sai.
- [ ] Đánh giá chi phí tìm kiếm, thu thập và xử lý.
- [ ] Đề xuất tần suất chạy phù hợp.
- [ ] Tổng hợp các vấn đề cần cải thiện trước khi mở rộng.

**Điều kiện hoàn thành:** Nhóm có đủ dữ liệu thực tế để đánh giá chất lượng, chi phí và khả năng duy trì hệ thống.

## 5. Phân công trách nhiệm

Mỗi hạng mục có một người chịu trách nhiệm chính. Các thành viên khác có thể phối hợp hoặc rà soát nhưng không thay đổi quyền sở hữu công việc.

### 5.1. Dũng – Phụ trách Discovery và Hạ tầng dữ liệu

Phạm vi trách nhiệm:

- Tìm hiểu, kiểm thử và lựa chọn nhà cung cấp tìm kiếm.
- Xây dựng chiến lược truy vấn tìm kiếm doanh nghiệp.
- Chuẩn hóa thông tin doanh nghiệp và tên miền.
- Xây dựng schema, migration và index Supabase.
- Triển khai lưu trữ và cập nhật dữ liệu.
- Cấu hình kết nối và secrets cần thiết.
- Phối hợp thiết lập hạ tầng GitHub Actions.
- Đảm bảo dữ liệu có thể truy xuất và cập nhật nhất quán.

**Đầu ra chịu trách nhiệm:** Company Discovery, Company Data, Supabase và hạ tầng liên quan.

### 5.2. Phước – Phụ trách Crawler và Kỹ thuật Pipeline

Phạm vi trách nhiệm:

- Đánh giá và tái sử dụng crawler hiện có.
- Xây dựng cơ chế thu thập website chính thức.
- Xử lý robots.txt và sitemap.
- Trích xuất nội dung và metadata.
- Xây dựng quy trình làm sạch dữ liệu.
- Xây dựng orchestration giữa các module.
- Triển khai checkpoint, retry và idempotency.
- Xử lý các trường hợp website lỗi hoặc không truy cập được.
- Thực hiện kiểm thử kỹ thuật và tích hợp.

**Đầu ra chịu trách nhiệm:** Website Crawling, Content Processing và Pipeline Engineering.

### 5.3. Hải – Phụ trách AI Detection và Chất lượng dữ liệu

Phạm vi trách nhiệm:

- Triển khai logic phát hiện nhu cầu đào tạo.
- Ánh xạ taxonomy T03 thành nhãn kỹ thuật.
- Ánh xạ chủ đề và quy tắc loại trừ theo T04.
- Triển khai phân loại intent, status, role và qualification.
- Xây dựng cơ chế trích xuất bằng chứng.
- Kiểm tra tính nhất quán giữa nhãn và bằng chứng.
- Đề xuất và triển khai phương pháp AI kết hợp nếu cần.
- Triển khai scoring theo T05.
- Xây dựng tập dữ liệu đánh giá và kiểm thử chất lượng.
- Báo cáo các trường hợp phân loại sai và đề xuất hiệu chỉnh.

**Đầu ra chịu trách nhiệm:** Demand Detection, Classification, Scoring và Data Quality.

**Đối chiếu H01–H07 và đầu ra cần kiểm chứng (Hải):**

| Task | Đầu ra cần có | Trạng thái/phụ thuộc tại lượt review |
|---|---|---|
| H01 – Taxonomy chi tiết | Logic Intent/Status/Role/Qualification và topic/negative rules chuyển được thành rule | Đã bổ sung review vào T03/T04; còn ca `[!]` cần Tuyển chốt, chưa nghiệm thu H01 toàn bộ |
| H02 – Evaluation dataset | Mẫu website công khai có URL, snapshot/hash, nhãn chuẩn, evidence và lý do | Đã có pilot 12 trích đoạn nguồn thực và nhãn đề xuất, chưa có gold labels; chờ PIC review và bổ sung coverage theo mục 7.5 |
| H03 – Prompt/schema | Output theo contract T02, xử lý sai schema/refusal và các ca mơ hồ | Đã có schema, prompt theo chunk, parser nhận refusal/response rỗng và kiểm chứng quote; chưa thử model/API thực hoặc tích hợp toàn pipeline |
| H04 – Classifier API | Adapter provider/model được duyệt, giới hạn đầu vào, usage/cost và lỗi | Chờ phê duyệt provider/model và ngân sách phù hợp; không mặc định bật AI trả phí |
| H05 – Evidence validator | Quote đúng nguồn/hash/offsets và hỗ trợ kết luận, ca mismatch/thiếu ngữ cảnh | Đã có kiểm tra nguồn/hash/chunk/quote tại `app/detection/validation.py` và test; phần ngữ nghĩa, dữ liệu thực và tích hợp còn tiếp tục |
| H06 – Quality report | So sánh Rules/Hybrid, false positive/negative, đề xuất threshold có dữ liệu | Chưa có báo cáo đo; phụ thuộc H02, baseline chạy được và PIC review |
| H07 – Integration | Contract/sample JSON, ca kiểm thử Classification → Scoring → Persistence | Đã tích hợp processing → Rules/validator → checkpoint offline, resume theo chunk và callback có phiên bản; còn Scoring policy, store/upsert Supabase thực và review Phước/Dũng |

Scoring thực thi theo policy T05 do Tuyển chốt; Hải phụ trách chất lượng đầu vào/logic và phối hợp Phước tích hợp, Dũng lưu trữ. Không chuyển quyền quyết định trọng số/ngưỡng sang classifier.

**Tiến độ kỹ thuật đợt 1 (Hải – 16/12/2026):** Triển khai phần schema H03 và kiểm chứng nguồn/evidence H05 trong `app/detection/`, kiểm thử tại `tests/test_detection_contract.py`. Lệnh `.venv/Scripts/python.exe -m unittest discover -s tests -v` đạt **37/37 tests** (25 test Detection mới và 12 test crawler/pipeline hiện có), không gọi AI/mạng ngoài trong test. Đã kiểm tra sai schema/enum/kiểu dữ liệu, confidence không hợp lệ, trạng thái chunk mâu thuẫn, quote/offset/hash/nguồn sai, nội dung chưa đọc và bảo toàn kết quả tốt khi chunk khác lỗi. Đây là kết quả kiểm thử kỹ thuật bằng dữ liệu synthetic, chưa phải báo cáo chất lượng nghiệp vụ H06 hoặc nghiệm thu H03/H05 toàn bộ.

**Tiến độ kỹ thuật đợt 2 (Hải – 16/12/2026):** Thêm baseline Rules, kiểu ứng viên nội bộ theo chunk và prompt/provider-independent parser tại `app/detection/rules.py`, `candidates.py`, `prompt.py`; không gọi API. `.venv/Scripts/python.exe -m unittest discover -s tests` đạt **66/66 tests**, gồm 29 test Rules/prompt mới và 37 test trước đó. Đã kiểm tra tiếng Việt/Anh, multi-topic, role provider/buyer theo hoạt động, phủ định, bên thứ ba, status/topic còn mở, quote/offsets, refusal, dữ liệu website có chỉ dẫn và giới hạn ký tự. Rules bảo thủ chỉ match mẫu rõ; phần không match giữ review để đo false negative sau này. H02/H06 chưa có dữ liệu thực nghiệm, H04 chưa triển khai; H07 còn tổng hợp kết quả/lý do review và tích hợp callback/checkpoint với Phước/Dũng.

**Tiến độ H02 đợt 3 (Hải – 16/12/2026):** Chọn 17 URL từ domain nhà phát hành để thu thập bằng `scripts/collect_detection_samples.py`; đọc robots, giới hạn tốc độ/dung lượng, không vượt challenge/403 và kiểm tra robots cho redirect. Thu được **12 mẫu nguồn thực** tại `tests/fixtures/detection/website_samples.jsonl`: 4 positive, 5 negative, 3 ambiguous; 11 tiếng Việt và 1 tiếng Anh, thuộc 5 nhóm FPT/Vietcombank/MISA/PV Power/Robusta. Danh sách nguồn/nhãn đề xuất ở `config/detection_sample_sources.json`; 5 nguồn không đạt được ghi riêng trong `tests/fixtures/detection/collection_report.json` (hai trang thiếu nội dung, HTTP 500, HTTP 403 và lỗi kết nối). Không lấy snippet tìm kiếm để thay nguồn không đọc được.

Mỗi mẫu chỉ lưu **trích đoạn tối đa 18 từ**, offsets trên `clean_text` tại lúc đọc, hash trích đoạn, hash/độ dài nội dung nguồn, URL cuối, thời điểm lấy và provenance robots. `snapshot_scope=excerpt_only` không có nghĩa đã lưu toàn trang; `source_content_hash` không thay bản nội dung toàn trang đã lưu để kiểm chứng offline. Không lưu HTML/toàn bài hoặc contact cá nhân. `app/detection/dataset.py` kiểm tra cấu trúc/provenance, không xác nhận nhãn nghiệp vụ. Toàn bộ mẫu để `annotation_status=pending_pic_review`, `split=unassigned`; positive là đề xuất hoạt động liên quan đào tạo, không mặc định nhu cầu mua hiện tại.

**Kết quả kiểm thử đợt 3:** `.venv/Scripts/python.exe -m unittest discover -s tests` đạt **83/83 tests**, gồm 17 test H02 mới về hash/offsets, domain, trạng thái annotation, excerpt, robots/redirect/403 và tính nhất quán giữa manifest/mẫu/log. Test không gọi mạng; đợt thu thập nguồn thực là thao tác riêng có ghi thời điểm. Chưa có phép đo accuracy/precision/recall trên các nhãn đề xuất này.

**Tiến độ H07 đợt 4 (Hải – 16/12/2026):** `RulesPageDetector` trong `app/detection/engine.py` tổng hợp chunk thành output **detection-output-v2**, giữ `chunk_reviews` độc lập với lỗi kỹ thuật và signal. Bộ đọc vẫn hỗ trợ v1. `PipelineOrchestrator` kiểm chứng schema/nguồn/evidence trước khi lưu, không tự đánh dấu mọi chunk thành công; chỉ bỏ qua kết quả hoàn tất có cùng nguồn/version/processing key/layout. Chunk tốt và review được dùng lại khi chunk khác lỗi; đổi nội dung, Detection version, cấu hình chunk hoặc bật/đổi phiên bản downstream callback sẽ xử lý lại.

**Kiểm thử H07:** `.venv/Scripts/python.exe -m unittest discover -s tests` đạt **116/116 tests** (33 test H07 mới và 83 test trước). Có ca pipeline → Detection → checkpoint, review-only, cache hỏng, schema/quote sai, lỗi store/callback, nguồn crawler sai company/domain, khởi tạo lại pipeline và dùng lại chunk tốt, đổi version/chế độ/chunk policy, partial/truncated và CLI offline. CLI có `--detect-rules`; không gọi AI, không lấy secrets và không ghi DB thật trong test.

**Giới hạn nghiệm thu:** Checkpoint hiện là in-memory phục vụ test/local; khởi tạo lại đối tượng pipeline với cùng store chưa chứng minh dữ liệu sống qua một runner mới. `CheckpointStore` bổ sung đọc kết quả cũ (`detection_output`, `chunk_layout_hash`, `processing_key`) và trạng thái company theo key. Dũng/Phước cần lưu kết quả/checkpoint trong cùng giao dịch, đọc lại đúng metadata (gồm processing key và số company partial tách khỏi failed), bảo đảm downstream upsert idempotent và kiểm thử kết nối Supabase thực; key chưa biết phải để `None` để tránh bỏ qua sai. Logic scoring vẫn theo T05 chờ PIC chốt, chưa tự chấm hoặc phát hành `ready` chỉ vì pipeline completed.

### 5.4. Tuyển – Phụ trách sản phẩm và nghiệp vụ

Phạm vi trách nhiệm:

- Xây dựng và duy trì bộ tài liệu T01–T06.
- Đảm bảo các quyết định triển khai phù hợp phạm vi T01.
- Hoàn thiện taxonomy và quy tắc nghiệp vụ.
- Xác định ý nghĩa của các nhãn và tiêu chí chấm điểm.
- Quyết định mức độ ưu tiên các chức năng.
- Rà soát kết quả phát hiện nhu cầu.
- Đánh giá các trường hợp phân loại sai dưới góc độ nghiệp vụ.
- Đưa ra tiêu chí nghiệm thu.
- Tổng hợp tiến độ và các vấn đề còn tồn tại.
- Chuẩn bị báo cáo kết quả MVP và phương án chi phí để trình người có thẩm quyền.

**Đầu ra chịu trách nhiệm:** Product Requirements, Business Rules, Business QA và Acceptance.

## 6. Nguyên tắc phối hợp và quản lý công việc

- Mỗi thành viên chịu trách nhiệm cập nhật trực tiếp vào phần việc thuộc phạm vi của mình.
- Không tạo tài liệu riêng hoặc bản sao của T01–T06.
- Các tài liệu gốc là nguồn thông tin thống nhất của nhóm.
- Thành viên có thể sử dụng Git branch và Pull Request để kiểm tra thay đổi kỹ thuật, nhưng kết quả tài liệu cuối cùng phải được cập nhật vào file gốc.
- Chỉ đánh dấu `[x]` khi công việc thực sự hoàn thành.
- Sử dụng `[!]` khi bị chặn hoặc cần quyết định từ thành viên khác.
- Sử dụng `[ ]` khi chưa thực hiện.
- Vấn đề chưa thống nhất phải được ghi rõ nội dung, người phụ trách và quyết định cần có.

## 7. Chiến lược kiểm thử

### 7.1. Kiểm thử đơn vị

Kiểm tra từng module độc lập:

- Chuẩn hóa doanh nghiệp.
- Xác minh tên miền.
- Trích xuất nội dung.
- Làm sạch văn bản.
- Phân loại nhu cầu.
- Trích xuất bằng chứng.
- Chấm điểm.
- Phát hiện trùng lặp.

### 7.2. Kiểm thử tích hợp

Kiểm tra khả năng trao đổi dữ liệu giữa các thành phần:

- Discovery → Verification.
- Verification → Crawling.
- Crawling → Content Processing.
- Content Processing → Demand Detection.
- Demand Detection → Classification.
- Classification → Scoring.
- Scoring → Supabase.

### 7.3. Kiểm thử nghiệp vụ

Cần có dữ liệu đại diện cho các trường hợp:

- Doanh nghiệp tìm kiếm đơn vị đào tạo bên ngoài.
- Doanh nghiệp có nhu cầu đào tạo nội bộ.
- Doanh nghiệp tuyển dụng nhân sự dữ liệu.
- Doanh nghiệp tổ chức workshop cho khách hàng.
- Doanh nghiệp triển khai AI nhưng không có nhu cầu đào tạo rõ ràng.
- Đơn vị đào tạo quảng bá khóa học của chính mình.
- Nội dung không liên quan đến Data hoặc AI.
- Nội dung trùng lặp trên nhiều trang.
- Nội dung không có ngày đăng.
- Nội dung không đủ bằng chứng.

### 7.4. Kiểm thử an toàn và thu thập dữ liệu

- Chỉ truy cập website và nội dung công khai.
- Không vượt qua cơ chế đăng nhập hoặc biện pháp kiểm soát truy cập.
- Tuân thủ robots.txt và giới hạn thu thập phù hợp.
- Không truy cập địa chỉ IP nội bộ, địa chỉ riêng hoặc dịch vụ metadata.
- Kiểm tra chuyển hướng URL để tránh truy cập tài nguyên không an toàn.
- Giới hạn số trang và tốc độ truy cập.
- Không thu thập thông tin cá nhân không cần thiết.

### 7.5. Tập đánh giá và kiểm thử Detection/Scoring (Hải)

- **Dữ liệu nguồn:** H02 lưu URL website chính thức, company/page ID, snapshot `clean_text`, hash, ngày thu thập/ngày đăng nếu có, ngôn ngữ và phạm vi nội dung đã đọc. Nhãn chuẩn gồm intent, demand_status, role, qualification, tập topics, quote/offsets và lý do; giữ riêng metadata nguồn thiếu/lỗi.
- **Độ bao phủ:** Có positive/negative/ambiguous tiếng Việt/Anh, sáu intent, TOP01–TOP07 khi có mẫu phù hợp, multi-topic, buyer/provider, tuyển dụng, hoạt động cũ, ngày thiếu/sai và trang thiếu ngữ cảnh. Nếu nhóm nào chưa có mẫu thì báo cáo thiếu coverage, không tuyên bố đạt cho nhóm đó.
- **Gán nhãn:** Hải chuẩn bị nhãn/lý do, Tuyển review ngữ nghĩa và giải quyết bất đồng. Ca chưa chốt tại T03–T05 giữ ambiguous, không ép thành ground truth; thống kê riêng số mẫu chưa thể đánh giá.
- **Tách tập:** Giữ tập phát triển và tập đánh giá độc lập, tránh cùng trang/company/sự kiện lộ ở cả hai tập; ghi phiên bản tập dữ liệu, taxonomy, rules, prompt/model, chunk và scoring. Không dùng tập đánh giá để vừa chỉnh rule vừa báo cáo kết quả cuối mà không có tập kiểm tra độc lập.
- **Fixture và dữ liệu thực:** Fixture/synthetic dùng kiểm tra lỗi kỹ thuật và contract; mẫu website có nguồn dùng đánh giá nghiệp vụ. Báo cáo tách hai loại, không tính ví dụ minh họa trong T02–T05 thành doanh nghiệp được phát hiện thực tế.

| Nhóm kiểm thử | Điều kiện cần chứng minh |
|---|---|
| Nhãn và schema | Sáu intent/enum T03 hợp lệ; `processing_status` không lẫn `demand_status`; JSON rỗng/sai kiểu/enum lạ/refusal không thành kết quả thành công |
| Evidence | Quote đúng chuỗi và offsets của bản nguồn/hash; giữ chủ thể, phủ định và thời gian; không tạo timeline/budget/contact |
| Topic/negative rules | Multi-topic không nhân lead; provider/tuyển dụng/keyword-only không biến thành buyer demand; kiểm tra cả mẫu bị Rules lọc mất |
| Chunk/giới hạn | Lỗi hoặc chưa đọc hết giữ trạng thái từng chunk và review; không coi `partial_truncated` hoặc trang JS/PDF chưa đọc là âm tính toàn trang |
| Resume/reprocessing | Detector lỗi, lưu kết quả lỗi, job ngắt và đổi taxonomy/rules đều chạy lại đúng phần; không bỏ qua chỉ vì hash giữ nguyên hoặc company bị đánh dấu hoàn tất |
| Scoring | Tổng/điểm thành phần đúng T05, không cộng lặp topic, missing không bị giả thành dữ liệu đầy đủ; ngưỡng/freshness theo policy được chốt |
| Persistence | Lưu kết quả hợp lệ, lỗi/review/loại trừ và phiên bản đúng chỗ; retry/upsert không tạo tín hiệu trùng, không báo thành công khi chưa lưu được |

- **Báo cáo:** Precision/recall/F1 và lỗi theo intent/role/status/qualification; topic micro/macro F1 và exact match; quote validation, schema error và review rate. Tách độ chính xác phân loại, độ đúng số học của scoring và đánh giá ưu tiên nghiệp vụ của Tuyển. Mỗi chỉ số phải nêu tập đo, cỡ mẫu và nhóm không đủ dữ liệu.
- `[!]` **Hải & Tuyển:** Chốt cỡ mẫu/độ bao phủ tối thiểu, tiêu chí gán nhãn và ngưỡng chấp nhận sau vòng thử nghiệm đầu. Đã có pilot H02 tại mục 5.3, còn nhãn chờ PIC review; chưa có báo cáo đo chất lượng bằng gold labels.
- **Review pilot H02:** Tuyển kiểm tra `proposed_labels`, `annotation_reason`, `review_reasons` với URL nguồn; trường `null` giữ ca chưa quyết, không ép vào một enum để đủ dữ liệu. Bản Việt/Anh cùng sự kiện FPT và các trang cùng nhóm doanh nghiệp không được chia sang các tập độc lập khác nhau khi xây holdout.
- `[!]` **Hải – bổ sung coverage H02:** Pilot có đề xuất nhãn TOP01/02/03/04, gồm đào tạo nội bộ, quảng bá khóa học/sản phẩm, tuyển dụng thông thường và một yêu cầu hệ thống có hạng mục đào tạo BI trong quá khứ. Chưa có coverage TOP05/06/07 hoặc bằng chứng external demand hiện tại được review; các nhãn topic/chủ thể còn cần PIC kiểm tra. Một mẫu tuyển trainer/hướng dẫn phần mềm MISA giữ ambiguous với topic chưa rõ. Tiếp tục tìm nguồn phù hợp, không thay mẫu thiếu bằng synthetic hoặc dữ liệu từ mạng xã hội; excerpt ngắn có thể thiếu ngữ cảnh, cần người review mở nguồn. Không coi 12 mẫu là dataset đủ nghiệm thu.

## 8. Điều kiện nghiệm thu MVP

MVP chỉ được xem là hoàn thành khi đáp ứng các điều kiện sau:

### 8.1. Về chức năng

- [ ] Tìm kiếm được doanh nghiệp thuộc phạm vi T01.
- [ ] Xác minh được website chính thức.
- [ ] Thu thập được nội dung công khai từ website.
- [ ] Làm sạch và chuẩn hóa nội dung.
- [ ] Phát hiện được tín hiệu nhu cầu đào tạo.
- [ ] Phân loại được tín hiệu theo T03.
- [ ] Ánh xạ chủ đề theo T04.
- [ ] Chấm điểm theo T05.
- [ ] Xử lý dữ liệu trùng lặp.
- [ ] Lưu dữ liệu vào Supabase.
- [ ] Chạy được toàn bộ pipeline từ đầu đến cuối.

### 8.2. Về chất lượng

- [ ] Mỗi tín hiệu được giữ liên kết tới nguồn gốc.
- [ ] Có bằng chứng cụ thể cho các tín hiệu được phân loại.
- [ ] Không tự động coi tin tuyển dụng là nhu cầu đào tạo.
- [ ] Không tự động coi hoạt động ứng dụng công nghệ là nhu cầu đào tạo trực tiếp.
- [ ] Không nhầm nội dung quảng bá của nhà cung cấp với nhu cầu của bên mua.
- [ ] Có khả năng phát hiện và xử lý tín hiệu trùng lặp.
- [ ] Có tập dữ liệu kiểm tra thủ công và kết quả đánh giá.

### 8.3. Về vận hành

- [ ] Có thể chạy thủ công.
- [ ] Có thể chạy tự động theo lịch đã thống nhất.
- [ ] Có lịch sử các lần chạy.
- [ ] Có cơ chế xử lý lỗi và chạy lại.
- [ ] Không tạo dữ liệu trùng khi chạy lại.
- [ ] Có hướng dẫn cấu hình và vận hành.
- [ ] Không để lộ API key hoặc thông tin xác thực.

### 8.4. Về nghiệm thu nghiệp vụ

- [ ] Tuyển rà soát các tín hiệu mẫu.
- [ ] Hải xác nhận kết quả phân loại và chất lượng dữ liệu.
- [ ] Phước xác nhận độ ổn định của crawler và pipeline.
- [ ] Dũng xác nhận khả năng lưu trữ và truy xuất dữ liệu.
- [ ] Nhóm thống nhất kết quả chạy thử.

### 8.5. Bằng chứng nghiệm thu phần Detection và Data Quality (Hải)

- [ ] Có kết quả chạy baseline Rules và validator theo JSON contract T02; Hybrid nếu dùng có provider/model được duyệt và log usage.
- [ ] Có tập đánh giá nguồn thực được review, phiên bản tập và nhãn giải quyết bất đồng; báo cáo tách khỏi fixture/synthetic.
- [ ] Có báo cáo H06 ghi rõ lỗi, cỡ mẫu, coverage, threshold đề xuất và giới hạn; Tuyển xác nhận ngưỡng và điều kiện phát hành kết quả.
- [ ] Các ca chặn như evidence bịa/sai, provider thành buyer và lỗi Detection bị bỏ qua khi resume đã được xử lý hoặc PIC quyết định rõ điều kiện nghiệm thu.
- [ ] Có kết quả tích hợp với Phước/Dũng cho lỗi từng chunk, lưu Supabase, rerun và đổi `detection_version` mà không nhân bản signal.
- [ ] Có giải thích điểm và snapshot đầu vào theo T05; không dùng điểm cao thay cho bằng chứng nhu cầu hoặc quy trình review.

Các checkbox nghiệm thu giữ trống đến khi có bằng chứng thực hiện. Việc Hải hoàn thành checklist review tài liệu tại mục 12 không thay thế các điều kiện này.

## 9. Kế hoạch vận hành sau khi hoàn thành MVP

### 9.1. Quy trình vận hành

1. GitHub Actions kích hoạt pipeline theo lịch.
2. Hệ thống tìm kiếm doanh nghiệp mới hoặc cập nhật danh sách doanh nghiệp hiện có.
3. Website được xác minh và đưa vào danh sách thu thập.
4. Crawler thu thập nội dung mới.
5. Nội dung được làm sạch và chuẩn hóa.
6. Hệ thống phát hiện, phân loại và chấm điểm tín hiệu.
7. Kết quả được lưu vào Supabase.
8. Lịch sử chạy và các lỗi được ghi nhận.
9. Nhóm kiểm tra định kỳ chất lượng dữ liệu và hiệu quả hoạt động.

### 9.2. Theo dõi vận hành

Các chỉ số cần theo dõi:

- Số doanh nghiệp được phát hiện.
- Số website xác minh thành công.
- Số website thu thập thành công.
- Số trang nội dung thu thập được.
- Số tín hiệu nhu cầu được phát hiện.
- Số tín hiệu đủ điều kiện.
- Phân phối tín hiệu theo mức điểm.
- Tỷ lệ dữ liệu trùng lặp.
- Tỷ lệ lỗi thu thập.
- Tỷ lệ tín hiệu có đầy đủ bằng chứng.
- Thời gian chạy pipeline.
- Chi phí phát sinh theo từng lần chạy.

### 9.3. Xử lý sự cố

| Sự cố | Hướng xử lý |
|---|---|
| Nhà cung cấp tìm kiếm lỗi | Ghi log, retry có giới hạn và thông báo người phụ trách |
| Website không truy cập được | Ghi nhận lỗi, thử lại theo chính sách |
| Supabase lỗi kết nối | Không đánh dấu batch hoàn thành; lưu trạng thái để chạy lại |
| AI API lỗi nếu có sử dụng | Retry có giới hạn hoặc chuyển sang xử lý bằng quy tắc nếu phù hợp |
| Pipeline dừng giữa chừng | Tiếp tục từ checkpoint gần nhất |
| Dữ liệu bị trùng | Kiểm tra khóa định danh và cơ chế upsert |
| Phân loại sai | Lưu trường hợp lỗi, đưa vào tập đánh giá và điều chỉnh quy tắc |

### 9.4. Rà soát kỹ thuật từ Crawler và Pipeline Engineering (Phước)

- **Rà soát Giai đoạn 2 (Crawling & Content Processing) và Giai đoạn 5 (Orchestration):**
  - Thứ tự triển khai hợp lý; GĐ 2 có thể triển khai song song với phần Discovery (GĐ 1) trên tập website doanh nghiệp Việt Nam mẫu trước khi kết nối hoàn chỉnh với Supabase.
  - Đề xuất bổ sung nhóm trang **Thông báo / Mua sắm / Mời thầu** (`/thong-bao`, `/moi-thau`, `/tender`, `/rfp`) vào danh sách trang ưu tiên ở GĐ 2 để đồng bộ với T02.
- **Xác nhận khả năng tái sử dụng module trong `upstream/sellbird/`:**
  - Tái sử dụng trực tiếp `public_http.py` (`PublicHTTPTransport`, `public_http_client`, `UnsafeURLError`) để đáp ứng đầy đủ kiểm thử an toàn SSRF và redirect tại mục 7.4.
  - Tái sử dụng chọn lọc helper từ `collectors/discover.py` (`normalize_domain`, `is_junk`, `name_matches_domain`, `site_name_from_html`) và `collectors/profile.py` (`_resolve_site`, `looks_like_challenge`, `_strip_code`, `_text`, `_page_title`, `_page_date`, `fold_accents`, `nfc`).
  - Không dùng nguyên khối `ProfileCollector` (có `detect_people` ngoài phạm vi T01 và phụ thuộc SQLite cũ); không sử dụng `ats.py`, `startups.py`, `recommended.py`.
  - Viết mới: kiểm tra `robots.txt`, phân tích `sitemap.xml`, bounded same-domain crawler, content cleaner và pipeline orchestrator (checkpoint/retry/idempotency).
- **Rà soát kế hoạch kiểm thử (Mục 7) và xử lý sự cố (Mục 9.3):**
  - Với kiểm thử đơn vị (mục 7.1), sử dụng bộ HTML fixture lưu sẵn (saved HTML fixtures) để kiểm thử trích xuất nội dung, `published_at`, phát hiện challenge và chống SSRF ổn định, không phụ thuộc mạng ngoài.
  - Bổ sung nguyên tắc xử lý sự cố: chỉ retry tối đa 2–3 lần có exponential backoff cho lỗi tạm thời (`Timeout`, lỗi mạng, `429`, `5xx`); **không retry** cho `403`, `404`, `410`, `UnsafeURLError`, login wall hoặc CAPTCHA.
- **Xác nhận khả năng triển khai GitHub Actions:**
  - Khả thi hoàn toàn cho MVP với Python và HTTP tĩnh (`httpx`) ở cả 2 chế độ chạy thủ công (`workflow_dispatch`) và chạy định kỳ (`schedule`).
  - Cần cấu hình `timeout-minutes` phù hợp, giới hạn quy mô batch mỗi lần chạy để tránh quá thời gian runner và lưu toàn bộ checkpoint/lịch sử chạy trên Supabase.
- **Rà soát điều kiện nghiệm thu kỹ thuật (Mục 8.1, 8.3):**
  - Các điều kiện chức năng và vận hành đều khả thi theo kiến trúc T02; cần phối hợp Dũng hoàn tất schema checkpoint và cấu hình GitHub Actions Secrets trước GĐ 5.

**Điểm `[!]` cần team xác nhận trong T06:**
- `[!]` **(Tuyển & Dũng):** Chốt quy mô batch mục tiêu cho mỗi lần chạy GitHub Actions trong MVP (đề xuất 30–50 doanh nghiệp/batch với `MAX_PAGES_PER_DOMAIN = 15–20`) và mốc kiểm thử kết nối Supabase/workflow. **Cập nhật quyết định:** Tuyển đã xác nhận tạo GitHub Secrets; batch, kết nối và chạy end-to-end vẫn cần bằng chứng kiểm thử riêng.
- `[!]` **(Tuyển):** Đồng bộ `README.md` mục 6 (đang ghi Railway) với `T01`/`T02`/`T06` (MVP dùng GitHub Actions + Supabase Free; Railway là phương án mở rộng sau MVP).

### 9.5. Theo dõi chất lượng và xử lý sự cố Detection (Hải)

| Chỉ số | Cách đếm/ý nghĩa đề xuất |
|---|---|
| Detection hoàn tất | Số trang `classified` trên số trang đủ điều kiện được đưa vào Detection; đây là hoàn tất kỹ thuật, không phải review nghiệp vụ đã duyệt. Fail/partial/pending báo riêng |
| Schema/evidence error rate | Số output lỗi schema hoặc evidence trên số output đã kiểm tra tương ứng; không gộp timeout/chunk chưa gọi vào mẫu số này |
| Review rate | Báo riêng tỷ lệ signal `needs_review` trên số signal có kết quả và tỷ lệ chunk có `chunk_reviews` trên số chunk đã phân tích; không làm mất review-only chunk hoặc cộng chunk chưa xử lý thành ứng viên giả |
| Coverage bị hụt | Số trang truncated và ký tự chưa đọc, chunk failed/pending; JS bỏ qua và URL PDF/DOCX chưa parse báo riêng, không gọi là false negative đã biết |
| Chất lượng nhãn/topic | Precision/recall/F1 trên mẫu có nhãn chuẩn độc lập; số tín hiệu phát hiện trong run không thay thế phép đo chất lượng |
| Tín hiệu mới/trùng | Đếm theo tín hiệu đã lưu/upsert thành công sau dedup; số topic/chunk/lần quan sát không làm tăng số signal duy nhất |
| Usage | Số request, retry, input/output tokens khi provider trả được và chi phí có căn cứ theo model/cấu hình; thiếu usage ghi không xác định, không tự coi bằng 0 |

- **Phạm vi đếm:** Mỗi báo cáo ghi `scan_run_id`, đơn vị trang/chunk/signal, phiên bản Detection/Scoring, mẫu số và các phần bị loại khỏi mẫu số. Mẫu số bằng 0 ghi không xác định thay vì tỷ lệ 0%; Dũng/Phước phối hợp bảo đảm log đủ dữ liệu để tính.
- **Lỗi AI/validator:** Retry lỗi tạm thời có giới hạn theo T02; refusal/schema/quote lỗi ghi reason và giữ review/chạy lại. Rules fallback nếu có phải ghi nguồn phân loại và qua validator; không tự sinh signal hoặc gán `not_training_demand` vì AI lỗi.
- **Lỗi pipeline/lưu trữ:** Không coi detection/company hoàn tất khi kết quả chưa lưu thành công, còn chunk lỗi hoặc phiên bản thay đổi. H07 đã sửa skip theo hash/version, thêm kiểm chứng output và phạm vi processing key/layout trong orchestrator; cần adapter Supabase và kiểm thử persistent thực trước khi nghiệm thu resume qua runner.
- **Phân loại sai:** Lưu ID nguồn, evidence, output, nhãn reviewer và reason; đánh giá nguyên nhân do nguồn/chunk/rule/model hay policy. Chỉ đưa mẫu vào tập phát triển để sửa lỗi khi vẫn giữ tập đánh giá độc lập; thay đổi rule/topic ảnh hưởng nhãn phải đổi `detection_version`.
- **Re-score:** Freshness tính một lần tại `scored_at` theo quyết định T05; rerun không tự làm mới điểm. Khi thay policy/đầu vào, re-score có chủ đích cần giữ lịch sử và không thay bản chất nhãn.
- `[!]` **Phước & Dũng, Hải phối hợp:** Review tích hợp H07 và lưu nguyên output v2/chunk reviews, phiên bản, key/layout trong checkpoint Supabase. Nhánh SQL D04 mới của Dũng đã được đối chiếu nhưng chưa merge tại thời điểm này; chưa sửa migration hoặc truy cập DB thật. Bộ đếm/coverage và persistence thực vẫn cần kiểm chứng.

### Chốt phiên làm việc 16/12/2026 – Hải

- `[x]` Review PR #2 của Dũng tại `f3ed994` với Detection H07 trên main; kết quả chi tiết và ca tái hiện ghi trực tiếp trong T02, mục 3.5 «Review PR #2 của Dũng – bàn giao Detection».
- `[x]` Bổ sung guard H07: company `unverified` không được gọi crawler hoặc dùng lại checkpoint completed; ghi lỗi kỹ thuật riêng, không tạo tín hiệu âm tính và không chặn company hợp lệ khác trong batch.
- `[x]` Kiểm thử offline: 118/118 tests trên main; kết hợp thêm 4 tests Discovery của PR đạt 122/122. Không gọi Serper/AI trả phí, không áp dụng SQL lên database thật; chưa merge PR #2.
- `[!]` **Dũng, Phước phối hợp:** Sửa xác minh chính chủ/kiểm tra scheme của URL; thống nhất lưu key/counter H07 và kiểm thử round-trip checkpoint. Xác nhận database mới hay đã có schema để chọn cách áp dụng SQL an toàn. Các test hiện có chưa thay thế kiểm thử các điểm này.
- `[!]` **Tuyển & Hải:** 12 trích đoạn pilot H02 vẫn chờ duyệt nhãn; H04 chờ model/API/ngân sách; H06 chờ tập chuẩn độc lập và báo cáo chất lượng trước khi chốt threshold. Đóng phiên làm việc hôm nay không đồng nghĩa hoàn thành H01–H07 hoặc nghiệm thu MVP.

## 10. Chi phí và phương án mở rộng

### 10.1. Nguyên tắc ngân sách

- Sử dụng Supabase Free cho MVP.
- Ưu tiên các thành phần có thể triển khai bằng mã nguồn Python và GitHub Actions.
- Không mặc định sử dụng dịch vụ AI trả phí.
- Không tự ý phát sinh chi phí dịch vụ ngoài phạm vi đã được phê duyệt.
- Các khoản chi phí phải được tổng hợp để người có thẩm quyền xem xét.

### 10.2. Các nhóm chi phí cần đánh giá

| Nhóm chi phí | Nội dung |
|---|---|
| Search Provider | Chi phí tìm kiếm và phát hiện doanh nghiệp |
| Crawling | Chi phí hạ tầng hoặc dịch vụ thu thập website nếu phát sinh |
| Database | Chi phí lưu trữ và truy vấn Supabase |
| AI API | Chi phí phân loại và trích xuất thông tin nếu được sử dụng |
| Automation | Chi phí GitHub Actions hoặc hạ tầng chạy bổ sung nếu vượt giới hạn miễn phí |
| Maintenance | Chi phí bảo trì, sửa lỗi và nâng cấp hệ thống |

### 10.3. Các phương án vận hành cần so sánh

Nhóm cần chuẩn bị các phương án để trình người có thẩm quyền:

| Phương án | Đặc điểm |
|---|---|
| Phương án A – Tiết kiệm | Chạy với tập doanh nghiệp nhỏ, ưu tiên dịch vụ miễn phí, tần suất thấp |
| Phương án B – Cân bằng | Mở rộng tập doanh nghiệp, chạy định kỳ thường xuyên hơn, có thể sử dụng một số dịch vụ trả phí |
| Phương án C – Mở rộng | Tăng quy mô thu thập, tần suất, năng lực xử lý và khả năng sử dụng AI API |

Mỗi phương án cần có:

- Quy mô doanh nghiệp dự kiến.
- Số trang cần thu thập.
- Tần suất chạy.
- Số lượt tìm kiếm dự kiến.
- Nhu cầu sử dụng AI API.
- Chi phí ước tính theo tháng.
- Các giới hạn và rủi ro.

**Lưu ý:** Tần suất chạy và ngân sách cuối cùng chưa được chốt tại T01. Nhóm có trách nhiệm xây dựng phương án và báo cáo để người có thẩm quyền quyết định. Tuyển không tự phê duyệt ngân sách dịch vụ trả phí.

## 11. Các rủi ro và biện pháp giảm thiểu

| Rủi ro | Ảnh hưởng | Biện pháp |
|---|---|---|
| Kết quả tìm kiếm thiếu doanh nghiệp phù hợp | Giảm độ bao phủ | Thử nghiệm và cải thiện truy vấn |
| Website không có sitemap hoặc cấu trúc khó thu thập | Thiếu nội dung | Kết hợp sitemap và thu thập liên kết có giới hạn |
| Nội dung không thể hiện rõ nhu cầu | Phân loại sai | Ưu tiên bằng chứng và cho phép trạng thái không chắc chắn |
| AI phân loại sai | Tăng tín hiệu giả | Kiểm chứng bằng chứng và tập đánh giá thủ công |
| Ngày đăng không chính xác | Chấm điểm sai tính mới | Phân biệt ngày đăng, ngày cập nhật và ngày thu thập |
| Dữ liệu trùng lặp | Sai số thống kê | Thiết kế khóa định danh và kiểm tra trùng lặp |
| Chi phí tăng khi mở rộng | Vượt ngân sách | Giới hạn quy mô và theo dõi chi phí |
| Thay đổi website | Crawler lỗi | Retry, log và kiểm tra định kỳ |
| Dữ liệu không được cập nhật | Tín hiệu lỗi thời | Xây dựng cơ chế thu thập lại và cập nhật trạng thái |

## 12. Checklist hoàn thiện tài liệu T06

### Dũng – Phụ trách Discovery và Hạ tầng dữ liệu

- [ ] Rà soát thứ tự triển khai Discovery và Supabase.
- [ ] Xác nhận tính khả thi của hạ tầng và cách quản lý secrets.
- [ ] Rà soát các hạng mục liên quan đến chi phí nhà cung cấp tìm kiếm.
- [ ] Xác nhận khả năng theo dõi dữ liệu và lịch sử chạy.
- [ ] Bổ sung nhận xét trực tiếp vào T06 gốc.

### Phước – Phụ trách Crawler và Kỹ thuật Pipeline

- [x] Rà soát các giai đoạn Crawling, Content Processing và Orchestration.
- [x] Xác nhận khả năng tái sử dụng các module trong repository hiện tại.
- [x] Rà soát kế hoạch kiểm thử và xử lý sự cố.
- [x] Xác nhận khả năng triển khai GitHub Actions.
- [x] Rà soát điều kiện nghiệm thu kỹ thuật.
- [x] Bổ sung nhận xét trực tiếp vào T06 gốc.

**Các điểm `[!]` Phước ghi nhận trong T06 (Mục 9.4) đang chờ chốt:**
1. `[!]` **(Tuyển & Dũng)** Chốt quy mô batch cho mỗi lần chạy GitHub Actions trong MVP (đề xuất 30–50 doanh nghiệp/batch) và mốc kiểm thử Supabase/workflow. Tuyển đã xác nhận tạo GitHub Secrets; chưa thay cho kết quả chạy kết nối thực tế.
2. `[!]` **(Tuyển)** Đồng bộ `README.md` mục 6 (Railway vs GitHub Actions + Supabase Free) cho khớp với `T06`.

### Hải – Phụ trách AI Detection và Chất lượng dữ liệu

- [x] Rà soát kế hoạch triển khai Demand Detection và Classification.
- [x] Xác nhận các bước kiểm thử taxonomy và scoring.
- [x] Rà soát tập dữ liệu đánh giá và các chỉ số chất lượng.
- [x] Đề xuất cách kiểm tra false positive và false negative.
- [x] Rà soát điều kiện nghiệm thu nghiệp vụ.
- [x] Bổ sung nhận xét trực tiếp vào T06 gốc.

**Phạm vi review:** Đã bổ sung kế hoạch Detection H01–H07, phương pháp kiểm thử/đánh giá, bằng chứng nghiệm thu và theo dõi chất lượng. Checklist này ghi nhận review tài liệu, không xác nhận dataset/classifier/validator hoặc MVP đã hoàn thành.

**Các điểm `[!]` Hải ghi nhận trong T06:**

1. `[!]` **(GĐ 3 – Tuyển & Hải)** Chốt các ranh giới nhãn/topic và scoring còn mở tại T03–T05 trước khi dùng các ca đó làm rule/nhãn chuẩn production.
2. `[!]` **(Mục 5.3, 7.5 – Hải & Tuyển)** Pilot H02 đã có 12 trích đoạn nguồn thực/nhãn đề xuất ở đợt 3; cần PIC review, bổ sung coverage và tạo tập đánh giá độc lập trước H06. Schema/validator và Rules/prompt đã có module/test; model/API và tích hợp vẫn chưa nghiệm thu toàn bộ.
3. `[!]` **(Mục 7.5, 8.5 – Tuyển & Hải)** Chốt cỡ mẫu, threshold và tiêu chí chấp nhận sau khi có dữ liệu.
4. `[!]` **(GĐ 3, Mục 5.3 – Tuyển/Hải)** Xác nhận provider/model, giới hạn token/usage và ngân sách được duyệt trước thử nghiệm API có phí.
5. `[!]` **(Mục 9.5 – Phước & Dũng, Hải phối hợp)** Pipeline/validator và resume theo chunk đã có test offline đợt 4. Còn review contract v2, ánh xạ store/processing key và nghiệm thu SQL/upsert/checkpoint Supabase thực.

### Tuyển – Phụ trách sản phẩm và nghiệp vụ

- [x] Xây dựng khung kế hoạch triển khai tổng thể.
- [x] Đề xuất phạm vi MVP và các chức năng chưa triển khai.
- [x] Phân công trách nhiệm theo vai trò.
- [x] Đề xuất các giai đoạn và điều kiện nghiệm thu.
- [ ] Tổng hợp phản hồi của ba thành viên.
- [ ] Điều chỉnh kế hoạch theo các tài liệu T01–T05 đã được phê duyệt.
- [ ] Thống nhất các mốc triển khai và ưu tiên.
- [ ] Hoàn thiện báo cáo phương án chi phí.
- [ ] Xác nhận kế hoạch cuối cùng với cả nhóm.

## 13. Điều kiện hoàn thành T06

T06 được xem là hoàn thành khi:

1. Các giai đoạn triển khai được thống nhất.
2. Mỗi hạng mục có một người chịu trách nhiệm chính.
3. Thứ tự triển khai phù hợp với kiến trúc T02.
4. Các nội dung triển khai phù hợp với T03, T04 và T05.
5. Điều kiện kiểm thử và nghiệm thu được thống nhất.
6. Quy trình vận hành và xử lý sự cố được xác nhận.
7. Phương án chi phí và các giả định vận hành được làm rõ.
8. Cả bốn thành viên xác nhận kế hoạch.

**Lưu ý:** Hoàn thành T06 đồng nghĩa với việc nhóm thống nhất kế hoạch triển khai. Không đồng nghĩa với việc MVP đã được xây dựng hoặc nghiệm thu.

## Lịch sử thay đổi

| Phiên bản | Ngày | Nội dung | Trạng thái |
|---|---|---|---|
| V1.0 | 15/12/2026 | Xây dựng kế hoạch triển khai và vận hành MVP ban đầu | Chờ nhóm rà soát |
| V1.0 | 16/12/2026 | Hải review kế hoạch H01–H07, dataset/kiểm thử, nghiệm thu và theo dõi chất lượng Detection | Còn triển khai và PIC chốt các điểm mở |
