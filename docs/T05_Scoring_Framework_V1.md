# T05 – KHUNG CHẤM ĐIỂM TÍN HIỆU NHU CẦU ĐÀO TẠO

**Mã tài liệu:** T05  
**Phiên bản:** V1.0  
**Trạng thái:** Hoàn thành bản dự thảo của PIC – Chờ nhóm rà soát  
**Dự án:** Sellbird B2B Training Demand Radar  
**Người phụ trách:** Tuyển – Phụ trách sản phẩm và nghiệp vụ  
**Tài liệu liên quan:** T01, T02, T03, T04, T06.

---

## 1. Mục đích

T05 quy định cách đánh giá, chấm điểm và xếp thứ tự ưu tiên các tín hiệu nhu cầu đào tạo được Sellbird phát hiện từ website chính thức của doanh nghiệp.

Khung chấm điểm hướng tới các mục tiêu:

- Ưu tiên những doanh nghiệp có bằng chứng rõ ràng về nhu cầu đào tạo bên ngoài.
- Phân biệt nhu cầu thực tế với các tín hiệu gián tiếp hoặc mang tính tham khảo.
- Đánh giá mức độ phù hợp và độ tin cậy của bằng chứng.
- Xem xét thời gian xuất hiện của tín hiệu.
- Giúp nhóm hiểu được lý do một tín hiệu nhận được số điểm cụ thể.
- Hỗ trợ MCNA ưu tiên các cơ hội kinh doanh đào tạo B2B.

**Lưu ý:** Điểm số thể hiện mức độ tiềm năng của tín hiệu, không đồng nghĩa với việc doanh nghiệp chắc chắn mua khóa đào tạo hoặc ký hợp đồng.

## 2. Nguyên tắc chấm điểm

Hệ thống chấm điểm tuân theo các nguyên tắc:

1. **Ưu tiên mức độ rõ ràng của nhu cầu:** Doanh nghiệp chủ động tìm kiếm đơn vị đào tạo bên ngoài phải được ưu tiên hơn tín hiệu gián tiếp.
2. **Đánh giá dựa trên bằng chứng:** Mọi điểm số phải có cơ sở từ nội dung thực tế được thu thập.
3. **Đảm bảo phù hợp về chủ đề:** Tín hiệu phải liên quan đến các chủ đề đào tạo thuộc phạm vi Sellbird.
4. **Xem xét tính thời điểm:** Tín hiệu mới thường có giá trị ưu tiên cao hơn tín hiệu cũ.
5. **Xem xét bối cảnh doanh nghiệp:** Thông tin doanh nghiệp giúp đánh giá mức độ phù hợp nhưng không thể thay thế bằng chứng về nhu cầu đào tạo.
6. **Có khả năng giải thích:** Phải truy xuất được điểm số của từng tiêu chí.
7. **Không tự suy diễn:** Thiếu dữ liệu không được mặc định là tín hiệu tốt.
8. **Chấm điểm theo từng tín hiệu:** Một doanh nghiệp có thể có nhiều tín hiệu với mức điểm khác nhau.

## 3. Cấu trúc điểm tổng

Điểm tối đa đề xuất: 100 điểm.

| Tiêu chí | Điểm tối đa |
|---|---:|
| Mức độ rõ ràng của nhu cầu | 35 |
| Mức độ phù hợp của chủ đề | 20 |
| Chất lượng bằng chứng | 20 |
| Tính mới của tín hiệu | 15 |
| Mức độ phù hợp của doanh nghiệp | 10 |
| **Tổng cộng** | **100** |

Công thức:

`Tổng điểm = Điểm nhu cầu + Điểm chủ đề + Điểm bằng chứng + Điểm thời gian + Điểm doanh nghiệp`

Mỗi tiêu chí được chấm độc lập. Tổng điểm là tổng của năm thành phần.

## 4. Chi tiết các tiêu chí chấm điểm

### 4.1. Mức độ rõ ràng của nhu cầu – 35 điểm

Đánh giá mức độ thể hiện nhu cầu đào tạo của doanh nghiệp.

| Loại tín hiệu | Điểm đề xuất |
|---|---:|
| `looking_for_provider` – Tìm kiếm đơn vị đào tạo bên ngoài | 35 |
| `internal_training` – Nhu cầu đào tạo nội bộ | 25 |
| `hiring_trainer_expert` – Tuyển dụng giảng viên hoặc chuyên gia | 20 |
| `workshop_event` – Hội thảo, workshop, chương trình đào tạo | 15–25 |
| `technology_adoption` – Triển khai, ứng dụng công nghệ | 5–10 |
| `not_training_demand` – Không phải nhu cầu đào tạo | Loại trừ |

Quy định bổ sung:

- `looking_for_provider` nhận điểm cao nhất khi doanh nghiệp thể hiện rõ mong muốn tìm kiếm đơn vị, đối tác hoặc chuyên gia đào tạo bên ngoài.
- `internal_training` nhận điểm thấp hơn vì chưa có bằng chứng về ý định thuê đơn vị đào tạo.
- `hiring_trainer_expert` cần phân biệt tuyển nhân sự chính thức với tìm kiếm chuyên gia theo hợp đồng để triển khai đào tạo.
- `workshop_event` phụ thuộc vào mục đích và đối tượng tham gia. Chương trình đào tạo nhân viên nội bộ có thể có giá trị cao hơn sự kiện quảng bá công khai.
- `technology_adoption` chỉ là tín hiệu gián tiếp, không được xem là nhu cầu đào tạo trực tiếp.
- `not_training_demand` không được đưa vào nhóm cơ hội đủ điều kiện.

Các trường hợp chưa rõ phải tuân theo định nghĩa và quy tắc phân loại tại T03.

### 4.2. Mức độ phù hợp của chủ đề – 20 điểm

Đánh giá mức độ liên quan giữa tín hiệu phát hiện được và các chủ đề đào tạo thuộc phạm vi MCNA.

| Mức độ phù hợp | Điểm đề xuất |
|---|---:|
| Khớp trực tiếp với chủ đề đào tạo được phê duyệt | 20 |
| Có liên quan rõ ràng | 15 |
| Chỉ liên quan gián tiếp | 5–10 |
| Không đủ thông tin để xác định | 0 |
| Thuộc chủ đề bị loại trừ | Loại trừ |

Quy định:

- Danh sách chủ đề và cách phân loại phải tuân theo T04.
- Không tự suy diễn mối liên hệ giữa nội dung doanh nghiệp và chủ đề đào tạo.
- Một tín hiệu có thể liên quan đến nhiều chủ đề.
- Không cộng điểm lặp lại chỉ vì một tín hiệu chứa nhiều từ khóa.
- Tần suất xuất hiện của từ khóa không được sử dụng làm căn cứ duy nhất để đánh giá mức độ phù hợp.

**Phụ thuộc T04:** Chỉ hoàn thiện chính thức tiêu chí này sau khi danh sách chủ đề và quy tắc loại trừ được thống nhất.

### 4.3. Chất lượng bằng chứng – 20 điểm

Đánh giá mức độ đáng tin cậy và cụ thể của nội dung được trích xuất.

| Chất lượng bằng chứng | Điểm đề xuất |
|---|---:|
| Bằng chứng rõ ràng, cụ thể, trực tiếp | 20 |
| Bằng chứng tương đối rõ nhưng thiếu một phần bối cảnh | 15 |
| Bằng chứng liên quan nhưng gián tiếp hoặc chưa đầy đủ | 10 |
| Bằng chứng yếu, chung chung hoặc mơ hồ | 5 |
| Không có bằng chứng sử dụng được | 0 |

Các yếu tố đánh giá:

- Nội dung có trực tiếp hỗ trợ kết luận về nhu cầu hay không.
- Nguồn có phải website chính thức của doanh nghiệp hay không.
- Bằng chứng có thể hiện hoạt động, nhu cầu hoặc mục tiêu cụ thể hay không.
- Có lưu được nội dung gốc và đường dẫn nguồn hay không.
- Nội dung trích xuất có giữ đủ ngữ cảnh để tránh hiểu sai hay không.

**Quy tắc bắt buộc:** Không có bằng chứng sử dụng được thì không được xác nhận là cơ hội có nhu cầu trực tiếp, bất kể tổng điểm các tiêu chí khác.

### 4.4. Tính mới của tín hiệu – 15 điểm

Đánh giá mức độ gần đây của tín hiệu được phát hiện.

| Thời gian kể từ ngày đăng | Điểm đề xuất |
|---|---:|
| 0–30 ngày | 15 |
| 31–60 ngày | 12 |
| 61–90 ngày | 8 |
| 91–180 ngày | 4 |
| Trên 180 ngày | 0 |
| Không xác định được ngày đăng | 5 |

Quy định:

- Ưu tiên sử dụng ngày đăng gốc nếu có.
- Không nhầm ngày thu thập dữ liệu với ngày đăng nội dung.
- Nếu không xác định được ngày đăng, sử dụng mức điểm dành cho dữ liệu không rõ thời gian.
- Việc cập nhật một trang web không đồng nghĩa với việc nhu cầu đào tạo ban đầu vừa phát sinh.
- Tính mới được đánh giá trên từng tín hiệu.

### 4.5. Mức độ phù hợp của doanh nghiệp – 10 điểm

Đánh giá mức độ phù hợp của doanh nghiệp với phạm vi đối tượng mà Sellbird hướng tới.

| Trạng thái doanh nghiệp | Điểm đề xuất |
|---|---:|
| Xác minh là doanh nghiệp Việt Nam hoặc có trụ sở chính tại Việt Nam | 10 |
| Có khả năng thuộc phạm vi nhưng chưa xác minh đầy đủ | 5 |
| Nằm ngoài phạm vi địa lý đã thống nhất | Loại trừ |
| Không đủ thông tin để xác định | 0–5 |

Quy định:

- Tuân theo phạm vi địa lý đã được phê duyệt tại T01.
- Không tự giới hạn ngành nghề, quy mô hoặc loại hình doanh nghiệp.
- Quy mô và ngành nghề có thể được lưu để phục vụ phân tích, phân nhóm nhưng không tự động tạo thêm điểm thưởng.
- Điểm phù hợp doanh nghiệp không thể bù đắp cho việc thiếu bằng chứng về nhu cầu đào tạo.

## 5. Phân loại theo tổng điểm

Các ngưỡng điểm đề xuất:

| Tổng điểm | Mức ưu tiên | Ý nghĩa |
|---|---|---|
| 80–100 | Cao | Tín hiệu mạnh, cần được ưu tiên xem xét |
| 60–79 | Trung bình | Tín hiệu phù hợp, có bằng chứng tương đối tốt |
| 40–59 | Thấp | Tín hiệu yếu hoặc gián tiếp |
| 0–39 | Rất thấp | Tín hiệu có giá trị ưu tiên thấp |
| Loại trừ | Không đủ điều kiện | Không đưa vào nhóm cơ hội đủ điều kiện |

Các ngưỡng trên là đề xuất ban đầu, cần được kiểm chứng bằng dữ liệu thực tế trong giai đoạn thử nghiệm.

**Phân biệt ba khái niệm:**

- Điểm số: Mức độ mạnh và giá trị ưu tiên của tín hiệu.
- Phân loại nhu cầu: Ý nghĩa nghiệp vụ của tín hiệu theo T03.
- Trạng thái nhu cầu: Giai đoạn hiện tại của nhu cầu theo T03.

Ví dụ: Một tín hiệu được phân loại là `direct_demand` vẫn có thể nhận điểm thấp nếu bằng chứng yếu hoặc đã quá cũ. Ngược lại, tín hiệu gián tiếp có tổng điểm tương đối cao cũng không tự động trở thành nhu cầu trực tiếp.

## 6. Quy tắc loại trừ và điều kiện hợp lệ

Trước khi xem xét một tín hiệu là cơ hội đủ điều kiện, hệ thống phải kiểm tra:

1. Tín hiệu không có loại nhu cầu `not_training_demand`.
2. Tín hiệu không thuộc nhóm bị loại trừ theo T04.
3. Doanh nghiệp đáp ứng yêu cầu địa lý tại T01.
4. Tín hiệu có bằng chứng truy xuất được và đường dẫn nguồn.
5. Tín hiệu không phải bản trùng lặp của một tín hiệu đã tồn tại.
6. Nội dung quảng bá dịch vụ đào tạo từ phía nhà cung cấp không được phân loại thành nhu cầu mua dịch vụ nếu không có bằng chứng độc lập về ý định mua.

Các tín hiệu bị loại trừ vẫn cần lưu lại lý do để phục vụ kiểm tra và đánh giá chất lượng hệ thống.

**Không cho phép vượt qua điều kiện loại trừ chỉ vì tổng điểm cao.**

## 7. Chấm điểm nhiều tín hiệu trên cùng một doanh nghiệp

Hệ thống chấm điểm theo từng tín hiệu, không gán một điểm cố định cho toàn bộ doanh nghiệp.

Ví dụ:

| Doanh nghiệp | Tín hiệu | Loại nhu cầu | Điểm |
|---|---|---|---:|
| Công ty A | Tìm kiếm đối tác đào tạo AI bên ngoài | looking_for_provider | 92 |
| Công ty A | Tuyển dụng Data Analyst | not_training_demand | Loại trừ |
| Công ty A | Công bố kế hoạch ứng dụng AI nội bộ | technology_adoption | 48 |

Quy định:

- Mỗi tín hiệu có điểm số độc lập.
- Không tự động cộng điểm các tín hiệu của cùng một doanh nghiệp.
- Nội dung trùng lặp không được tạo lợi thế điểm số.
- Có thể sử dụng tín hiệu đủ điều kiện có điểm cao nhất để tóm tắt mức độ ưu tiên của doanh nghiệp, nhưng vẫn phải giữ liên kết tới từng tín hiệu riêng lẻ.
- Nhiều tín hiệu chỉ được xem là bằng chứng bổ sung khi chúng thực sự khác nhau và có nguồn độc lập hoặc nội dung mới.

## 8. Các trường dữ liệu phục vụ giải thích điểm số

Mỗi tín hiệu được chấm điểm cần có các trường:

| Tên trường | Ý nghĩa |
|---|---|
| `intent_score` | Điểm mức độ rõ ràng của nhu cầu |
| `topic_fit_score` | Điểm mức độ phù hợp chủ đề |
| `evidence_quality_score` | Điểm chất lượng bằng chứng |
| `freshness_score` | Điểm tính mới của tín hiệu |
| `company_fit_score` | Điểm mức độ phù hợp doanh nghiệp |
| `total_score` | Tổng điểm |
| `score_band` | Mức ưu tiên |
| `exclusion_reason` | Lý do loại trừ nếu có |
| `scoring_version` | Phiên bản quy tắc chấm điểm |
| `scored_at` | Thời điểm chấm điểm |
| `score_explanation` | Giải thích bằng ngôn ngữ tự nhiên về điểm số |

Ví dụ giải thích:

- Mức độ rõ ràng của nhu cầu: 35/35 – Doanh nghiệp trực tiếp tìm kiếm đơn vị đào tạo bên ngoài.
- Mức độ phù hợp chủ đề: 20/20 – Nội dung khớp trực tiếp với chủ đề AI đã được phê duyệt.
- Chất lượng bằng chứng: 20/20 – Có nội dung cụ thể trên website chính thức.
- Tính mới: 12/15 – Nội dung được đăng trong vòng 60 ngày.
- Mức độ phù hợp doanh nghiệp: 10/10 – Đã xác minh là doanh nghiệp Việt Nam.
- Tổng điểm: 97/100.

### 8.1. Rà soát kỹ thuật từ Crawler và Pipeline (Phước)

- **Khả năng thu thập dữ liệu đầu vào cho từng tiêu chí chấm điểm:**
  - *Mức độ rõ ràng (35đ) & Phù hợp chủ đề (20đ):* Content Processing cung cấp `clean_text` cùng cấu trúc `section_heading`/`paragraphs` cho Classifier (Hải).
  - *Chất lượng bằng chứng (20đ):* Pipeline cung cấp `official_url` đã xác minh, `canonical_url` (`source_url`), `page_title`, `content_hash` và văn bản sạch giữ ngữ cảnh để kiểm chứng bằng chứng nguyên văn.
  - *Tính mới (15đ):* Trích xuất `published_at` độc lập với `fetched_at`.
  - *Phù hợp doanh nghiệp (10đ):* Dựa trên `verification_status` và metadata doanh nghiệp Việt Nam từ bước Discovery & Website Verification (Dũng + Phước).
- **Trích xuất ngày đăng (`published_at`) và xử lý trường hợp không xác định:**
  - Trích theo thứ tự ưu tiên: JSON-LD (`datePublished`) → `<meta>` (`article:published_time`, `pubdate`) → `<time>` → mẫu ngày trong URL/nội dung (`_page_date`).
  - **Không** dùng `fetched_at` hoặc ngày cập nhật (`og:updated_time`) thay cho `published_at`.
  - Khi không xác định được ngày đăng (ví dụ trang Giới thiệu, Học viện), trả về `published_at = null` để áp dụng mức điểm không rõ thời gian (5 điểm tại mục 4.4) và theo dõi tỷ lệ thiếu ngày đăng.
- **Lưu bằng chứng và truy xuất đường dẫn nguồn:** Mọi tín hiệu sau chấm điểm đều giữ liên kết `company_id`, `page_id`, `canonical_url` (`source_url`), `evidence_text`, `content_hash` và `fetched_at` để kiểm tra ngược về trang nguồn.
- **Vị trí của bước chấm điểm trong pipeline:** Nằm ngay **sau `Demand Detection & Classification` (Hải) và trước `Data Storage` (Dũng)**, khớp Bước 6 tại T02 (`Classification → Scoring & Deduplication → Supabase`). Tín hiệu không đủ điều kiện vẫn lưu `exclusion_reason` để đánh giá chất lượng.
- **Tính lại điểm và tránh xử lý lặp:**
  - Khi crawl lại cùng `(company_id, canonical_url)`: nếu `content_hash` không đổi và `scoring_version` không đổi → bỏ qua không chạy lại Classifier và Scoring.
  - Khi nâng cấp `scoring_version` (điều chỉnh trọng số/ngưỡng T05): có thể chạy re-score trực tiếp từ dữ liệu tín hiệu đã phân loại trong Supabase mà không cần crawl lại website.

**Điểm `[!]` cần team xác nhận trong T05:**
- `[x]` **(Tuyển, Hải & Dũng):** Thống nhất `freshness_score` chỉ tính một lần tại `scored_at` hay có job định kỳ tính lại `freshness_score` / `total_score` theo tuổi của `published_at` mà không cần crawl lại website. -> Chốt phương án đầu tiên, tính một lần tại `scored_at`.

## 9. Kiểm thử và hiệu chỉnh khung chấm điểm

Phiên bản đầu tiên sử dụng phương pháp chấm điểm dựa trên quy tắc cố định.

Cần đánh giá khung chấm điểm trên một tập tín hiệu thực tế được kiểm tra thủ công.

Quy trình đề xuất:

1. Thu thập một tập tín hiệu đại diện từ dữ liệu đã quét.
2. Người phụ trách nghiệp vụ kiểm tra và gán nhãn mức độ phù hợp thực tế.
3. So sánh kết quả phân loại tự động với nhãn kiểm tra thủ công.
4. Kiểm tra phân phối điểm và các trường hợp nhận diện sai.
5. Xác định tiêu chí nào đang gây ra việc ưu tiên sai tín hiệu.
6. Điều chỉnh trọng số và ngưỡng điểm khi có đủ căn cứ.
7. Ghi nhận mọi thay đổi đã được phê duyệt vào lịch sử phiên bản.

Các chỉ số đánh giá đề xuất:

- Độ chính xác của nhóm tín hiệu ưu tiên cao.
- Tỷ lệ tín hiệu dương tính giả.
- Phân phối tín hiệu theo các mức điểm.
- Mức độ thống nhất giữa phân loại tự động và đánh giá thủ công.
- Tỷ lệ tín hiệu có đầy đủ bằng chứng.
- Tỷ lệ tín hiệu không xác định được ngày đăng.

Trong giai đoạn MVP, ưu tiên độ chính xác và khả năng giải thích hơn việc tăng số lượng tín hiệu được phát hiện.

## 10. Mối quan hệ với các tài liệu khác

| Tài liệu | Vai trò |
|---|---|
| T01 – Phạm vi và yêu cầu dự án | Xác định phạm vi địa lý và các ràng buộc chung |
| T02 – Kiến trúc hệ thống và luồng dữ liệu | Xác định vị trí của bước chấm điểm trong hệ thống |
| T03 – Phân loại nhu cầu đào tạo | Xác định loại nhu cầu, trạng thái, vai trò và mức độ đủ điều kiện |
| T04 – Chủ đề, ngành nghề và quy tắc loại trừ | Xác định chủ đề được chấp nhận và các tín hiệu cần loại bỏ |
| T05 – Khung chấm điểm | Xác định cách đánh giá và xếp thứ tự ưu tiên tín hiệu |
| T06 – Kế hoạch triển khai | Xác định cách triển khai, kiểm thử và vận hành |

T05 không được tự định nghĩa lại các khái niệm nghiệp vụ của T03 hoặc phạm vi chủ đề của T04.

## 11. Các quyết định nghiệp vụ cần xác nhận

Các nội dung dưới đây là đề xuất ban đầu, cần được nhóm rà soát hoặc kiểm chứng:

- [ ] Thống nhất năm tiêu chí chấm điểm.
- [ ] Phê duyệt hoặc điều chỉnh trọng số từng tiêu chí.
- [ ] Phê duyệt cách chấm điểm mức độ rõ ràng của nhu cầu.
- [ ] Hoàn thiện tiêu chí phù hợp chủ đề sau khi T04 được phê duyệt.
- [ ] Thống nhất tiêu chí đánh giá chất lượng bằng chứng.
- [ ] Thống nhất các mốc thời gian và cách xử lý ngày đăng không xác định.
- [ ] Thống nhất cách chấm điểm mức độ phù hợp doanh nghiệp.
- [ ] Phê duyệt các ngưỡng phân loại điểm ban đầu.
- [ ] Thống nhất điều kiện loại trừ và điều kiện hợp lệ.
- [ ] Thống nhất cách kiểm thử và hiệu chỉnh điểm số.

## 12. Checklist rà soát và hoàn thiện T05

### Dũng – Phụ trách Discovery và Hạ tầng dữ liệu

- [ ] Rà soát khả năng lưu trữ các trường điểm số trong Supabase.
- [ ] Rà soát kiểu dữ liệu, ràng buộc và cách xử lý giá trị rỗng.
- [ ] Rà soát yêu cầu lưu phiên bản quy tắc chấm điểm và lịch sử chấm điểm.
- [ ] Rà soát khả năng chấm điểm độc lập nhiều tín hiệu trên cùng một doanh nghiệp.
- [ ] Rà soát việc xử lý trùng lặp và tính lại điểm khi tín hiệu thay đổi.
- [ ] Bổ sung nhận xét trực tiếp vào tài liệu T05 gốc.

### Phước – Phụ trách Crawler và Kỹ thuật Pipeline

- [x] Rà soát khả năng thu thập dữ liệu đầu vào cho từng tiêu chí chấm điểm.
- [x] Rà soát khả năng trích xuất ngày đăng và xử lý trường hợp không xác định được ngày.
- [x] Rà soát khả năng lưu bằng chứng và truy xuất đường dẫn nguồn.
- [x] Rà soát vị trí của bước chấm điểm trong luồng xử lý dữ liệu.
- [x] Rà soát việc tính lại điểm và tránh xử lý lặp.
- [x] Bổ sung nhận xét trực tiếp vào tài liệu T05 gốc.

**Điểm `[!]` Phước ghi nhận trong T05 (Mục 8.1) đang chờ chốt:**
1. `[x]` **(Tuyển, Hải & Dũng)** Xác nhận cơ chế tính lại `freshness_score` theo thời gian (tính cố định tại `scored_at` hay có job re-score định kỳ theo tuổi `published_at`).

### Hải – Phụ trách AI Detection và Chất lượng dữ liệu

- [ ] Rà soát tính nhất quán giữa điểm nhu cầu và bộ phân loại tại T03.
- [ ] Rà soát sự phụ thuộc của điểm chủ đề vào T04.
- [ ] Rà soát tính khả thi của việc chấm điểm và kiểm chứng bằng chứng.
- [ ] Rà soát cách xử lý ngày đăng không xác định và dữ liệu thiếu.
- [ ] Rà soát công thức tính điểm và các điều kiện loại trừ.
- [ ] Đề xuất tập dữ liệu kiểm thử thủ công và phương pháp hiệu chỉnh.
- [ ] Bổ sung nhận xét trực tiếp vào tài liệu T05 gốc.

### Tuyển – Phụ trách sản phẩm và nghiệp vụ

- [x] Xác định mục tiêu của khung chấm điểm.
- [x] Đề xuất các tiêu chí và trọng số ban đầu.
- [x] Đề xuất các mức phân loại điểm.
- [x] Xác định nguyên tắc chấm điểm nghiệp vụ.
- [ ] Rà soát phản hồi kỹ thuật từ Dũng, Phước và Hải.
- [ ] Giải quyết các quyết định nghiệp vụ còn mở.
- [ ] Đồng bộ tiêu chí chủ đề và loại trừ với T04 đã được phê duyệt.
- [ ] Phê duyệt phiên bản T05 cuối cùng.

## 13. Điều kiện hoàn thành T05

T05 được xem là hoàn thành khi:

1. Nhóm thống nhất các tiêu chí và trọng số chấm điểm.
2. Logic chấm điểm nhất quán với T03.
3. Điểm chủ đề và quy tắc loại trừ thống nhất với T04.
4. Việc thu thập bằng chứng và dữ liệu thời gian có tính khả thi.
5. Các trường dữ liệu và cơ chế quản lý phiên bản được thống nhất.
6. Nhóm thống nhất ngưỡng điểm và điều kiện đủ tư cách.
7. Khung chấm điểm được rà soát trên một tập tín hiệu thực tế.
8. Cả bốn thành viên xác nhận hoàn thành.

**Lưu ý:** T05 được phê duyệt đồng nghĩa với việc nhóm thống nhất thiết kế chấm điểm. Điều đó không có nghĩa hệ thống đã được lập trình, kiểm thử hoặc hiệu chỉnh thành công trên môi trường vận hành thực tế.

## Lịch sử thay đổi

| Phiên bản | Ngày | Nội dung | Trạng thái |
|---|---|---|---|
| V1.0 | 15/12/2026 | Xây dựng khung chấm điểm ban đầu | Chờ nhóm rà soát |
