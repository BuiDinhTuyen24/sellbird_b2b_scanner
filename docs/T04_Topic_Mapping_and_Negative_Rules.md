# T04 – TOPIC MAPPING & NEGATIVE RULES

**Tên file:** `T04_Topic_Mapping_and_Negative_Rules.md`  
**Phiên bản:** V1.0  
**Document Owner:** Tuyển – Product/Business Owner  
**Trạng thái:** Business Owner Draft Completed – Pending Team Review  
**Phụ thuộc:** T01 – Product Requirements; T02 – System Architecture & Data Flow; T03 – Business Demand Taxonomy

---

## 1. Purpose – Mục đích

Tài liệu này xác định:

- Các nhóm chủ đề đào tạo mà Sellbird cần phát hiện.
- Cách ánh xạ nội dung thực tế trên website doanh nghiệp vào từng nhóm chủ đề.
- Cách xử lý các nội dung đề cập đến Data, AI và công nghệ nhưng không thể hiện nhu cầu đào tạo.
- Những quy tắc loại trừ nhằm hạn chế false positive.
- Cách xử lý nội dung có nhiều chủ đề hoặc chưa đủ thông tin để phân loại.

T04 là cơ sở nghiệp vụ cho Demand Detection và Scoring Framework tại T05.

## 2. Topic Scope – Phạm vi chủ đề

Sellbird tập trung phát hiện nhu cầu đào tạo liên quan đến Data, AI và các công nghệ có liên quan.

### 2.1. Danh sách topic chính

| Topic ID | Topic | Phạm vi nội dung |
|---|---|---|
| TOP01 | Data Analytics & Data Science | Phân tích dữ liệu, thống kê, dự báo, Machine Learning, Data Science |
| TOP02 | SQL & Python | SQL, database querying, Python programming, pandas, data manipulation |
| TOP03 | Business Intelligence & Data Visualization | Power BI, Tableau, dashboard, reporting, DAX, data visualization |
| TOP04 | AI & Generative AI | Artificial Intelligence, Generative AI, LLM, Prompt Engineering, RAG, AI Agents |
| TOP05 | Automation & Power Platform | Power Automate, Power Apps, workflow automation, process automation, low-code/no-code |
| TOP06 | Data Engineering & Data Infrastructure | ETL/ELT, data pipeline, data warehouse, data lake, Spark, orchestration, cloud data infrastructure |
| TOP07 | Other Related Topics | Các chủ đề Data/AI/technology khác có liên quan đến đào tạo nhưng chưa thuộc TOP01–TOP06 |

### 2.2. Topic priority

Các nhóm TOP01–TOP06 là nhóm chủ đề ưu tiên trong MVP.

TOP07 được sử dụng để tránh bỏ sót những tín hiệu có liên quan nhưng chưa nằm trong taxonomy chính. Các tín hiệu thuộc TOP07 cần được ghi nhận để đánh giá và cập nhật taxonomy khi cần thiết.

Không được tự động loại một tín hiệu chỉ vì topic của nó chưa nằm trong danh sách ưu tiên.

## 3. Topic Mapping Rules – Quy tắc ánh xạ chủ đề

### 3.1. Mapping theo ngữ cảnh

Việc phân loại phải dựa trên ý nghĩa và ngữ cảnh của nội dung, không chỉ dựa trên sự xuất hiện của từ khóa.

Ví dụ:

| Nội dung phát hiện | Topic phù hợp |
|---|---|
| Đào tạo nhân viên sử dụng Python để phân tích dữ liệu | TOP02 |
| Đào tạo Power BI cho phòng Kế toán | TOP03 |
| Tìm đối tác đào tạo Generative AI cho nhân sự | TOP04 |
| Đào tạo nhân viên xây dựng workflow tự động bằng Power Automate | TOP05 |
| Đào tạo đội ngũ xây dựng Data Pipeline | TOP06 |
| Đào tạo Machine Learning cho đội ngũ phân tích | TOP01 |

### 3.2. Một tín hiệu có thể có nhiều topic

Một nội dung có thể đề cập đến nhiều chủ đề đào tạo.

Ví dụ:

> Doanh nghiệp muốn đào tạo nhân viên sử dụng Python, SQL và Power BI để xây dựng hệ thống báo cáo nội bộ.

Kết quả mapping có thể gồm:

- TOP02 – SQL & Python
- TOP03 – Business Intelligence & Data Visualization

Nguyên tắc:

- Có thể gắn nhiều topic nếu nội dung thực sự đề cập đến nhiều nội dung đào tạo.
- Không gắn thêm topic chỉ vì hai chủ đề thường xuất hiện cùng nhau.
- Phải lưu được topic chính và topic phụ nếu hệ thống hỗ trợ.
- Không nhân bản một tín hiệu thành nhiều lead chỉ vì nó có nhiều topic.

### 3.3. Mapping khi nội dung chưa rõ

Nếu nội dung chỉ đề cập chung chung đến AI hoặc Data mà không đủ thông tin:

- Không tự suy diễn thành một khóa học cụ thể.
- Có thể gắn topic ở mức tổng quát nếu có căn cứ.
- Đánh dấu `unknown` hoặc mức độ không chắc chắn phù hợp theo T03.
- Giữ nguyên evidence để đánh giá lại.

## 4. Industry Context – Ngữ cảnh ngành nghề

Sellbird không giới hạn ngành nghề doanh nghiệp.

Ngành nghề được sử dụng để bổ sung ngữ cảnh cho tín hiệu, không phải điều kiện lọc cứng.

Ví dụ:

| Industry | Ngữ cảnh nhu cầu có thể gặp |
|---|---|
| Banking & Finance | Risk Analytics, BI, AI, Data Analytics |
| Manufacturing | Process Automation, Predictive Analytics, Data Engineering |
| Retail & E-commerce | Customer Analytics, BI, AI |
| Education | Data Analytics, AI, Automation |
| Healthcare | Data Analytics, AI, Data Management |
| Logistics & Transportation | Forecasting, Optimization, BI |
| Technology & IT | Python, Data Engineering, AI, Cloud |
| Real Estate | Business Analytics, BI, Automation |

Đây chỉ là ví dụ về ngữ cảnh, không phải quy tắc mặc định để kết luận doanh nghiệp có nhu cầu đào tạo.

Không được:
- Loại doanh nghiệp vì ngành nghề không nằm trong danh sách ví dụ.
- Tự suy luận nhu cầu đào tạo chỉ từ ngành nghề.
- Coi một ngành nghề là bằng chứng về nhu cầu mua dịch vụ đào tạo.

## 5. Negative Rules – Quy tắc loại trừ

Đây là phần quan trọng nhằm tránh việc hệ thống thu thập quá nhiều nội dung không có giá trị thương mại.

### 5.1. Keyword-only mention

**Không đủ điều kiện:** Nội dung chỉ nhắc đến Data, AI, Python, SQL hoặc các công nghệ liên quan nhưng không thể hiện hoạt động hay nhu cầu đào tạo.

Ví dụ:

- "Công ty đang ứng dụng AI trong hoạt động kinh doanh."
- "Python là một trong những ngôn ngữ lập trình phổ biến."
- "Xu hướng Data Analytics trong năm 2026."

Lý do: Có topic liên quan nhưng chưa có tín hiệu đào tạo.

### 5.2. Technology Adoption ≠ Training Demand

**Không mặc định là nhu cầu đào tạo:** Doanh nghiệp triển khai hoặc ứng dụng công nghệ.

Ví dụ:

- Triển khai hệ thống AI nội bộ.
- Xây dựng Data Warehouse.
- Chuyển đổi hệ thống sang Cloud.
- Tự động hóa quy trình bằng phần mềm.

Các nội dung này có thể được ghi nhận là `technology_adoption` theo T03, nhưng không được tự động nâng thành nhu cầu đào tạo.

Chỉ xem xét là nhu cầu đào tạo khi có thêm bằng chứng về hoạt động đào tạo hoặc nhu cầu tìm đơn vị đào tạo.

### 5.3. Recruitment ≠ Training Demand

Không xem tin tuyển dụng thông thường là nhu cầu đào tạo.

Ví dụ:

- Tuyển Data Analyst.
- Tuyển AI Engineer.
- Tuyển Python Developer.
- Tuyển Data Engineer.

Kể cả khi mô tả công việc yêu cầu kỹ năng AI/Data, điều đó không chứng minh doanh nghiệp đang tìm kiếm dịch vụ đào tạo.

Nếu doanh nghiệp tuyển dụng giảng viên hoặc chuyên gia đào tạo nội bộ, phân loại theo T03 và không tự động coi là nhu cầu thuê nhà cung cấp bên ngoài.

### 5.4. Training Provider / Course Promotion

Loại trừ nội dung doanh nghiệp đang quảng bá hoặc bán dịch vụ đào tạo của chính họ.

Ví dụ:

- Trung tâm quảng cáo khóa học Python.
- Công ty giới thiệu chương trình đào tạo AI dành cho khách hàng.
- Đơn vị tuyển sinh khóa học Data Analyst.

Các nội dung này thể hiện vai trò `provider`, không phải bằng chứng doanh nghiệp là bên mua dịch vụ đào tạo.

Lưu ý: Không loại toàn bộ doanh nghiệp. Chỉ loại tín hiệu không phù hợp; cùng một doanh nghiệp vẫn có thể phát sinh tín hiệu mua dịch vụ ở ngữ cảnh khác.

### 5.5. General Technology News

Không xem tin tức công nghệ thông thường là nhu cầu đào tạo.

Ví dụ:

- Giới thiệu sản phẩm AI mới.
- Tin tức về mô hình LLM.
- Bài viết phân tích xu hướng công nghệ.
- Tin doanh nghiệp đầu tư vào hạ tầng dữ liệu.

Chỉ giữ lại nếu nội dung có bằng chứng về hoạt động đào tạo hoặc nhu cầu tìm kiếm nhà cung cấp đào tạo.

### 5.6. Product / Service Promotion

Loại trừ nội dung quảng bá sản phẩm hoặc dịch vụ công nghệ không liên quan đến nhu cầu đào tạo.

Ví dụ:

- Bán phần mềm quản lý dữ liệu.
- Quảng cáo nền tảng AI.
- Giới thiệu dịch vụ triển khai hệ thống BI.
- Bán giải pháp tự động hóa.

Không nhầm nhu cầu mua giải pháp công nghệ với nhu cầu mua dịch vụ đào tạo.

### 5.7. Irrelevant or Unsupported Content

Loại trừ:

- Nội dung không liên quan đến Data/AI hoặc các chủ đề thuộc phạm vi.
- Nội dung không xác định được doanh nghiệp hoặc nguồn phát hành đáng tin cậy.
- Nội dung trùng lặp không tạo ra tín hiệu mới.
- Nội dung không có evidence thực tế để hỗ trợ kết luận.

## 6. Ambiguous Cases – Trường hợp cần đánh giá ngữ cảnh

| Case | Ví dụ | Hướng xử lý |
|---|---|---|
| Internal training | Doanh nghiệp tổ chức đào tạo AI cho nhân viên | `internal_training`, tiềm năng; chưa khẳng định tìm nhà cung cấp |
| External training | Doanh nghiệp tìm đối tác đào tạo Python | `looking_for_provider`, nhu cầu trực tiếp |
| Workshop | Doanh nghiệp tổ chức workshop AI | Kiểm tra đối tượng tham gia và mục đích |
| Hiring trainer | Tuyển chuyên gia đào tạo Power BI | Phân biệt tuyển nhân sự với thuê nhà cung cấp |
| Technology adoption | Doanh nghiệp triển khai AI | Tín hiệu bối cảnh, không tự động là nhu cầu đào tạo |
| Provider promotion | Trung tâm mở lớp Data Analytics | Vai trò provider, không phải buyer signal |
| Multi-topic training | Đào tạo SQL, Python và Power BI | Gắn nhiều topic nếu có bằng chứng |
| Unclear topic | Đào tạo chuyển đổi số | Chưa gán topic cụ thể nếu thiếu thông tin |

## 7. Evidence Requirements – Yêu cầu bằng chứng

Mỗi topic mapping và quyết định loại trừ phải có khả năng truy ngược về nội dung nguồn.

Thông tin tối thiểu:

- `evidence_text`: đoạn nội dung làm căn cứ.
- `source_url`: URL trang gốc.
- `page_title`: tiêu đề trang.
- `topic`: topic được gán, nếu có.
- `intent`: intent theo T03.
- `qualification`: mức độ phù hợp theo T03.
- `reason`: lý do gán topic hoặc loại trừ.
- `confidence`: mức độ tin cậy nếu classifier hỗ trợ.

Nguyên tắc:

1. Không tạo evidence không tồn tại trên website.
2. Không suy diễn topic từ một từ khóa đơn lẻ.
3. Nếu không đủ căn cứ, phải cho phép kết quả `unknown`.
4. Nội dung loại trừ vẫn nên lưu reason để phục vụ đánh giá chất lượng classifier.
5. Evidence phải gắn với đúng tín hiệu, không chỉ gắn chung với toàn bộ doanh nghiệp.

### 7.1. Đánh giá kỹ thuật từ Crawler & Content Processing (Phước)

- **Khả năng thu thập trang chứa tín hiệu đào tạo:** Crawler thu thập được các nhóm trang HTML công khai theo chiến lược ưu tiên tại T02 (`/dao-tao`, `/hoc-vien`, `/tin-tuc`, `/su-kien`, `/tuyen-dung`, `/hop-tac`, `/moi-thau`, `/gioi-thieu`). Có thể gắn thêm metadata `page_type` suy luận từ URL để hỗ trợ Classifier nhận diện sớm bối cảnh Negative Rules (ví dụ trang tuyển dụng `/careers` hay trang sản phẩm `/products`).
- **Trích xuất nội dung và bảo toàn ngữ cảnh:** Content Processing loại bỏ `<nav>`, `<footer>`, sidebar, banner và khối bài viết liên quan để tránh nhiễu từ khóa giả (tránh vi phạm mục 5.1 *Keyword-only mention*), đồng thời giữ cấu trúc tiêu đề mục (`section_heading`) và đoạn văn (`paragraphs`) đã chuẩn hóa Unicode NFC.
- **Giữ lại `evidence_text` và `source_url`:** Mọi trang xuất ra đều mang `page_id`, `canonical_url` (`source_url`), `page_title`, `content_hash` và `fetched_at`, đảm bảo cả tín hiệu đạt chuẩn lẫn tín hiệu bị loại trừ (mục 7 nguyên tắc 4) đều truy xuất ngược được về nguồn gốc.
- **Xử lý trang có nhiều tín hiệu / nhiều topic:**
  - Khi một chương trình đào tạo đề cập nhiều chủ đề (ví dụ Python, SQL và Power BI), việc giữ trọn đoạn/mục giúp Classifier gán nhiều topic (`TOP02`, `TOP03`) trên **cùng một tín hiệu**, không nhân bản thành nhiều lead (tuân thủ mục 3.2 và Quy tắc 9).
  - Khi một trang tổng hợp chứa nhiều hoạt động đào tạo khác nhau, ranh giới `section_heading`/`paragraphs` cho phép tách thành nhiều tín hiệu riêng biệt cùng trỏ về một `page_id` và `source_url`.
- **Giới hạn kỹ thuật ảnh hưởng đến Topic Mapping:**
  - Nội dung chi tiết chương trình đào tạo nằm trong ảnh poster, slide nhúng, bảng phức tạp hoặc file PDF đính kèm chưa trích xuất được trong MVP, có thể làm thiếu thông tin để gán topic cụ thể (cần giữ `TOP07` hoặc `unknown`).
  - Website SPA render hoàn toàn bằng JavaScript bị bỏ qua ở MVP (`js_rendered_skipped`).
  - Các trang quá ngắn (`low_context`) hoặc chỉ có từ viết tắt thiếu ngữ cảnh dễ gây nhầm lẫn topic, cần để Classifier trả về `unknown` thay vì suy diễn.

**Điểm `[!]` cần team xác nhận trong T04:**
- `[!]` **(Hải):** Xác nhận có cần Content Processing gắn thêm trường `page_type` suy luận từ URL (`careers`, `news`, `training`, `products`, `about`, `other`) để hỗ trợ lọc Negative Rules (mục 5.3, 5.4, 5.6) không.

## 8. Business Rules – Quy tắc nghiệp vụ tổng hợp

1. Topic mapping dựa trên ngữ cảnh, không dựa đơn thuần vào keyword.
2. TOP01–TOP06 là các nhóm chủ đề ưu tiên trong MVP.
3. TOP07 dùng để ghi nhận chủ đề liên quan chưa được phân loại cụ thể.
4. Không giới hạn ngành nghề, quy mô hoặc loại hình doanh nghiệp.
5. Industry chỉ là metadata/ngữ cảnh, không phải tiêu chí kết luận nhu cầu.
6. Technology adoption không mặc định là training demand.
7. Recruitment không mặc định là training demand.
8. Nội dung quảng bá khóa học của provider không được xem là buyer demand.
9. Một tín hiệu có thể có nhiều topic nhưng không được nhân bản thành nhiều lead.
10. Mọi kết luận phải có evidence truy xuất được.
11. Không đủ bằng chứng thì không ép classifier đưa ra kết luận.
12. Các quy tắc phân loại intent, status, business role và qualification phải tuân theo T03.

## 9. Relationship with Other Documents

| Document | Quan hệ với T04 |
|---|---|
| T01 – PRD | Xác định phạm vi sản phẩm và đối tượng doanh nghiệp |
| T02 – Architecture & Data Flow | Xác định vị trí Topic Mapping và Negative Rules trong pipeline |
| T03 – Business Demand Taxonomy | Định nghĩa intent, status, role và qualification |
| T04 – Topic Mapping & Negative Rules | Xác định chủ đề và quy tắc phân loại/loại trừ |
| T05 – Scoring Framework | Sử dụng topic và qualification để đánh giá mức độ ưu tiên |
| T06 – Data Requirements & KPI | Xác định dữ liệu cần lưu và chỉ số đánh giá chất lượng |

## 10. Team Review Checklist

Tất cả thành viên làm việc trực tiếp trên tài liệu T04 gốc. Không tạo file riêng hoặc bản V2/V3.

### 10.1. Tuyển – Product/Business Owner

- [x] Xây dựng danh sách topic ban đầu.
- [x] Xác định topic ưu tiên cho MVP.
- [x] Xác định nguyên tắc industry context.
- [x] Xây dựng negative rules.
- [x] Xây dựng các trường hợp ambiguous.
- [ ] Review feedback từ các thành viên.
- [ ] Chốt business rules và acceptance criteria.
- [ ] Finalize T04.

### 10.2. Hải – AI Detection & Data Quality Owner

- [ ] Review khả năng phân loại TOP01–TOP07.
- [ ] Kiểm tra topic có bị trùng lặp hoặc chồng lấn không.
- [ ] Đề xuất keyword/semantic indicators cho từng topic.
- [ ] Review negative rules và các trường hợp false positive.
- [ ] Xác định cách classifier xử lý multi-topic.
- [ ] Đề xuất phương pháp đánh giá topic mapping.
- [ ] Bổ sung trực tiếp vào T04 gốc.

### 10.3. Phước – Crawler & Pipeline Engineering Owner

- [x] Kiểm tra crawler có thu thập được các loại trang chứa tín hiệu đào tạo không.
- [x] Review khả năng trích xuất nội dung và ngữ cảnh.
- [x] Kiểm tra khả năng giữ lại evidence và source URL.
- [x] Đánh giá trường hợp một trang có nhiều tín hiệu/topic.
- [x] Đề xuất các giới hạn kỹ thuật ảnh hưởng đến topic mapping.
- [x] Bổ sung trực tiếp vào T04 gốc.

**Điểm `[!]` Phước ghi nhận trong T04 (Mục 7.1) đang chờ chốt:**
1. `[!]` **(Hải)** Xác nhận có cần Content Processing gắn thêm `page_type` suy từ URL để hỗ trợ Negative Rules hay không.

### 10.4. Dũng – Discovery & Data Infrastructure Owner

- [ ] Review khả năng lưu nhiều topic cho một signal.
- [ ] Review cấu trúc dữ liệu topic và industry.
- [ ] Kiểm tra khả năng lưu reason, confidence và evidence.
- [ ] Đánh giá khả năng truy vấn, thống kê topic và negative cases.
- [ ] Đề xuất điều chỉnh schema nếu cần.
- [ ] Bổ sung trực tiếp vào T04 gốc.

### 10.5. Completion Criteria

T04 chỉ được coi là hoàn thành khi:

- [ ] Danh sách topic được thống nhất.
- [ ] Topic priority được thống nhất.
- [ ] Industry context không tạo ra giới hạn ngoài T01.
- [ ] Negative rules đủ rõ để triển khai.
- [ ] Các ambiguous cases có hướng xử lý.
- [ ] Hải xác nhận tính khả thi của classification.
- [ ] Phước xác nhận khả năng thu thập evidence.
- [ ] Dũng xác nhận khả năng lưu trữ và truy vấn.
- [ ] Tuyển xác nhận business acceptance.
- [ ] Cả 4 thành viên sign-off.

**Lưu ý:** Hoàn thành T04 nghĩa là thống nhất được taxonomy chủ đề và quy tắc nghiệp vụ, không có nghĩa là classifier đã được code hoặc đạt chất lượng production.

## 11. Change Log

| Version | Date | Description | Owner |
|---|---|---|---|
| V1.0 | 15/12/2026 | Initial Business Owner Draft | Tuyển |

**Current Status:** Business Owner Draft Completed – Pending Team Review
