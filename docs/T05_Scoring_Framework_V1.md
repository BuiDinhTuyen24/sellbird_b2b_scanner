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

**Rà soát của Hải:** `intent_score` dùng nhãn đã được kiểm chứng theo T03; không tăng điểm chỉ vì classifier tự báo confidence cao. Thuê chuyên gia bên ngoài để đào tạo nhân viên cần được xét theo `looking_for_provider`/Rule 01, không chấm như tuyển trainer nội bộ chỉ vì có chữ “trainer”. Các trường hợp role/qualification chưa đủ rõ giữ review theo T02/T03.

- `[!]` **Tuyển – điểm trong khoảng và điều kiện áp dụng:** Cần quy tắc chọn điểm cụ thể cho `workshop_event` (15–25) và `technology_adoption` (5–10), kèm role/audience/qualification tương ứng. T03 còn điểm mở về qualification của tuyển trainer/workshop; chưa đủ cơ sở để tự chọn đầu trên của khoảng hoặc chấm theo tên intent đơn thuần.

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

**Rà soát của Hải:** Một tín hiệu SQL/Python/Power BI chỉ có một `topic_fit_score` tối đa 20, không cộng 20 cho mỗi mã TOP02/TOP03. `topics=[]` do thiếu ngữ cảnh không đồng nghĩa topic ngoài phạm vi; TOP07 không tự động bị loại trừ. Không dùng keyword count, industry hoặc vị trí topic trong mảng làm điểm phù hợp.

- `[!]` **Tuyển & Hải – mapping điểm Topic Fit:** Chốt điều kiện phân biệt mức 20/15/5–10 và cách xử lý TOP07; các ranh giới TOP01/TOP04, TOP02/TOP06 trong T04 chưa chốt phải giữ review. Không tự gán điểm cho một topic đang tranh luận để làm nhãn chuẩn đánh giá.


*Quy tắc điểm chốt*
### 1. Intent Scoring

| Mức đánh giá | Điều kiện | Điểm |
|---|---|---:|
| Direct demand | Có nhu cầu tìm kiếm/mua dịch vụ đào tạo bên ngoài | 35 |
| Internal training | Có nhu cầu đào tạo nhân sự nội bộ rõ ràng | 28 |
| Trainer recruitment | Tuyển giảng viên/chuyên gia đào tạo | 22 |
| Workshop | Có hoạt động workshop liên quan Data/AI | 18 |
| Contextual signal | Có tín hiệu công nghệ gián tiếp | 10 |
| No demand | Không có nhu cầu đào tạo phù hợp | 0 |

### 2. Topic Fit Scoring

| Mức đánh giá | Điều kiện | Điểm |
|---|---|---:|
| Strong fit | Topic phù hợp trực tiếp với nhu cầu | 20 |
| Partial fit | Có liên quan nhưng chưa rõ trọng tâm | 12 |
| Weak fit | Chỉ có bối cảnh liên quan | 5 |
| No fit | Không liên quan đến topic mục tiêu | 0 |

### 3. Evidence Scoring

| Mức đánh giá | Điều kiện | Điểm |
|---|---|---:|
| Strong evidence | Bằng chứng rõ ràng, cụ thể, có ngữ cảnh | 20 |
| Good evidence | Có bằng chứng nhưng thiếu một số chi tiết | 14 |
| Weak evidence | Bằng chứng gián tiếp, chưa đủ xác nhận | 7 |
| Invalid evidence | Không có bằng chứng hợp lệ | 0 |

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

**Rà soát của Hải:** Kiểm chứng quote/offset/hash là điều kiện về tính đúng của nguồn; mức 20/15/10/5 còn phụ thuộc evidence có hỗ trợ kết luận hay không. Quote tồn tại nhưng nói về khách hàng khác, phủ định nhu cầu hoặc chỉ là quảng cáo không được xem là bằng chứng trực tiếp của buyer demand. Quote sai hoặc không tồn tại là lỗi validation theo T02, không chỉ trừ xuống 0 rồi cho vượt điều kiện hợp lệ bằng các điểm khác.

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

**Rà soát của Hải:** Giữ phương án Tuyển đã chốt: tính freshness một lần tại `scored_at`; chạy lại cùng kết quả đã lưu không tự làm mới ngày hoặc điểm. `published_at=null` áp dụng 5 điểm theo baseline, đồng thời giữ rõ trạng thái thiếu ngày; không hiểu 5 điểm là bằng chứng tín hiệu mới. `completed` hoặc `ongoing` mô tả hoạt động theo T03, không được đổi thành nhu cầu mua mới vì freshness cao.

- `[x]` **Tuyển & Phước – quy ước ngày:** Chốt cách tính tuổi theo ngày/múi giờ, ranh giới 30/31, 60/61, 90/91, 180/181 và xử lý ngày đăng tương lai/sai định dạng. Đề xuất ghi lỗi ngày và review, không cho điểm “mới nhất” bằng cách ép tuổi âm về 0; chưa tự coi ngày lỗi là ngày không công bố để cộng 5 điểm.
  - **Cập nhật Phước:** Đã bổ sung kiểm tra ngày lịch hợp lệ (`date.fromisoformat`) và chặn ngày đăng tương lai (`> UTC today + 1 ngày` để chừa sai lệch múi giờ UTC+7..UTC+14) trong `_extract_iso_date` (`app/extraction/content_processor.py`). Ngày sai/tương lai hiện trả `None`; giữ `[!]` để Tuyển & Hải chốt quy ước múi giờ (`UTC` hay `UTC+7`), ranh giới 30/31 và việc tách cờ `date_invalid` khỏi `published_at=null`.
- Quy tắc tính điểm
### 4. Freshness Scoring

| Tuổi tín hiệu | Điểm |
|---|---:|
| 0–7 ngày | 15 |
| 8–14 ngày | 12 |
| 15–30 ngày | 9 |
| 31–45 ngày | 6 |
| 46–60 ngày | 3 |
| Trên 60 ngày | 0 |

### 5. Company Fit Scoring

| Mức đánh giá | Điều kiện | Điểm |
|---|---|---:|
| Verified | Xác minh được doanh nghiệp Việt Nam hoặc có trụ sở tại Việt Nam | 10 |
| Partially verified | Có thông tin doanh nghiệp nhưng chưa xác minh đầy đủ | 5 |
| Unverified | Không đủ bằng chứng xác định doanh nghiệp | 0 |

### Scoring Rules

- Không có ngày đăng đáng tin cậy: Freshness = 0.
- Ngày đăng trong tương lai: đánh dấu dữ liệu không hợp lệ.
- Múi giờ chuẩn: `Asia/Ho_Chi_Minh`.
- Freshness chỉ tính một lần tại `scored_at`, không tự động cập nhật.
- Company Fit chỉ đánh giá mức độ xác minh doanh nghiệp, không đánh đồng quy mô hoặc ngành nghề với chất lượng lead.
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

### 6.1. Kiểm tra trước khi chấm điểm và phát hành kết quả (Hải)

- **Đầu vào Detection:** Kiểm tra JSON, nhãn T03, topics T04, evidence và nguồn tương ứng theo T02. Nhận riêng `demand_status`, `business_role`, `qualification`, `processing_status`, `review_status`; không dùng một trường status chung cho cả nghiệp vụ và kỹ thuật.
- **Loại trừ có căn cứ:** `not_training_demand`, `qualification=excluded`, provider promotion hoặc các điều kiện loại trừ đã chốt được giữ reason phục vụ QA; không phát hành như cơ hội đủ điều kiện. Bản trùng liên kết về tín hiệu đã có, không tự tạo thêm cơ hội bằng cách tính điểm lại.
- **Thiếu dữ liệu/lỗi:** Detection lỗi, chunk chưa xử lý, `partial_truncated`, quote sai, nguồn chưa xác minh hoặc role/qualification chưa rõ cần được phân biệt với loại trừ có căn cứ. Giữ review/errors theo T02; không tự coi là negative và không điền điểm còn thiếu bằng 0 để làm tổng điểm hoàn chỉnh.
- **Phát hành:** Tín hiệu đang `needs_review` chưa được trình bày như cơ hội đã xác nhận. Nếu cần tính điểm thử để QA thì ghi rõ tính chất thử nghiệm và các đầu vào còn thiếu; điều kiện chuyển sang `ready` và ngưỡng confidence vẫn chờ Tuyển duyệt sau đánh giá.
- **Độc lập các chiều:** `score_band` không sửa intent, demand_status, role hoặc qualification; confidence không cộng trực tiếp vào tổng điểm. Tín hiệu bối cảnh có điểm cao vẫn là `contextual_signal`.
- `[x]` **Tuyển – điều kiện geography chưa xác minh:** Mục 4.5 cho 5 hoặc 0–5 điểm khi chưa rõ doanh nghiệp, trong khi mục 6 yêu cầu đáp ứng địa lý. Đề xuất giữ điểm thử/review, chưa phát hành cơ hội đủ điều kiện khi chưa xác minh; cần chốt điểm cụ thể và cổng hợp lệ, không tự coi domain `.vn` là bằng chứng trụ sở.
1. verified: Doanh nghiệp được xác minh tại Việt Nam → đủ điều kiện chấm điểm bình thường.
2. partially_verified: Có dấu hiệu doanh nghiệp Việt Nam nhưng chưa đủ bằng chứng → vẫn chấm điểm, nhưng đánh dấu cần review.
3. unverified: Không đủ thông tin xác định doanh nghiệp có thuộc phạm vi Việt Nam hay không → vẫn lưu dữ liệu, nhưng không đưa vào nhóm lead đủ điều kiện.
4. excluded: Xác định doanh nghiệp không thuộc phạm vi Việt Nam → loại khỏi tập lead.
- `[x]` **Tuyển – điểm cao với hoạt động cũ/bối cảnh:** Tín hiệu tìm provider quá 180 ngày vẫn có thể đạt `35+20+20+0+10=85`. Cần xác nhận cách hiển thị/đủ điều kiện cho hoạt động lịch sử, `completed` và `contextual_signal`; không tự thêm thời hạn hiệu lực, cap điểm hoặc đổi các trọng số hiện có.
1. direct_demand: Chấm điểm theo thang 100 bình thường.
2. potential_demand: Chấm điểm theo thang 100 bình thường.
3. contextual_signal: Vẫn chấm điểm để phục vụ phân tích, nhưng tổng điểm cuối cùng không vượt quá 39.
4. excluded: Không chấm điểm và không đưa vào danh sách lead.
5. Không dùng điểm số để thay đổi qualification; qualification phải dựa trên bằng chứng và quy tắc T03.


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
  - Khi crawl lại cùng `(company_id, canonical_url)`: chỉ bỏ qua Classifier nếu đã có kết quả Detection thành công, đủ phạm vi và đúng `content_hash` + `detection_version` theo T02. Chỉ tái sử dụng điểm nếu các đầu vào chấm điểm liên quan và `scoring_version` cũng không đổi; không dùng riêng phiên bản scoring để quyết định bỏ qua Detection.
  - Khi nâng cấp `scoring_version` (điều chỉnh trọng số/ngưỡng T05): có thể chạy re-score trực tiếp từ dữ liệu tín hiệu đã phân loại trong Supabase mà không cần crawl lại website.

**Điểm `[!]` cần team xác nhận trong T05:**
- `[x]` **(Tuyển, Hải & Dũng):** Thống nhất `freshness_score` chỉ tính một lần tại `scored_at` hay có job định kỳ tính lại `freshness_score` / `total_score` theo tuổi của `published_at` mà không cần crawl lại website. -> Chốt phương án đầu tiên, tính một lần tại `scored_at`.

### 8.2. Đầu vào và khả năng giải thích điểm số (Hải)

| Tiêu chí | Đầu vào cần bàn giao | Kiểm tra chất lượng |
|---|---|---|
| Intent Clarity | `intent`, `demand_status`, `business_role`, `qualification`, reason và evidence | Nhãn hợp lệ và nhất quán; không suy ra direct demand từ confidence hoặc điểm tổng |
| Topic Fit | `topics`, evidence và reason gán topic theo T04 | Gán theo hoạt động, không cộng trùng vì multi-topic; giữ các ca chưa chốt để review |
| Evidence Quality | `page_id`, `source_url`, `content_hash`, quote/offsets, kết quả validator | Đúng bản nội dung và hỗ trợ kết luận; không lấy quote match thay toàn bộ đánh giá chất lượng |
| Freshness | `published_at`, `scored_at`, trạng thái ngày thiếu/lỗi | Tách ngày nguồn với ngày crawl/detection; không giả ngày hoặc âm thầm làm mới điểm |
| Company Fit | Company ID, nguồn xác minh doanh nghiệp và phạm vi địa lý từ Dũng | `verification_status` của website chưa tự chứng minh geography; không tự suy ra từ industry/domain |

- **Bản giải thích:** Mỗi điểm thành phần cần kèm rule đã áp dụng và dữ liệu làm căn cứ; tổng chỉ là tổng năm thành phần trong giới hạn 35/20/20/15/10. Không chọn số trong khoảng chỉ để đạt mức Cao/Trung bình mong muốn.
- **Phiên bản:** Giữ `detection_version`/hash của kết quả đầu vào và `scoring_version` của chính sách điểm. Thay đổi trọng số/ngưỡng điểm có thể re-score từ Detection hợp lệ; thay taxonomy/rules ảnh hưởng nhãn phải re-detect trước, không chỉ re-score kết quả cũ.
- **Chạy lại:** Company metadata hoặc ngày nguồn được xác minh lại cũng có thể đổi đầu vào điểm dù nội dung trang giữ nguyên. Rerun kỹ thuật không tự thay `scored_at` để cộng điểm mới; re-score có chủ đích cần giữ bản điểm cũ, lý do, phiên bản và thời điểm mới.
- `[!]` **Dũng & Phước – lưu trữ:** Thống nhất nơi lưu điểm thành phần, null khi chưa đủ điều kiện, explanation, các phiên bản và lịch sử re-score. SQL hiện có `score` và `score_explanation`, chưa chứng minh đã lưu đầy đủ contract T05; không tự thêm migration trong lượt review này.

### 8.3. Ví dụ kiểm tra công thức theo baseline (Hải)

Ví dụ synthetic dưới đây chỉ kiểm tra công thức/điều kiện; không phải kết quả doanh nghiệp thực tế, nhãn chuẩn H02 hay phê duyệt chính sách điểm.

| Tình huống và giả định | Intent | Topic | Evidence | Freshness | Company | Tổng/kết quả |
|---|---:|---:|---:|---:|---:|---|
| Tìm provider có evidence trực tiếp, topic khớp, ngày đăng 31–60 ngày, geography đã xác minh | 35 | 20 | 20 | 12 | 10 | 97 – Cao theo ngưỡng dự thảo |
| Cùng điều kiện nhưng nguồn không công bố ngày đăng | 35 | 20 | 20 | 5 | 10 | 90 – Cao; vẫn phải ghi thiếu ngày |
| Đào tạo nội bộ, topic khớp, evidence tương đối rõ, không công bố ngày, geography đã xác minh | 25 | 20 | 15 | 5 | 10 | 75 – Trung bình; không đổi thành direct demand |
| Tìm provider với evidence trực tiếp, topic khớp, quá 180 ngày, geography đã xác minh | 35 | 20 | 20 | 0 | 10 | 85 – Cao theo phép tính; điều kiện hoạt động cũ còn chờ Tuyển chốt |
| Provider bán khóa AI, dù topic phù hợp và ngày mới | — | — | — | — | — | Loại trừ có lý do, không cộng điểm để vượt cổng |
| Detector lỗi hoặc quote không khớp | — | — | — | — | — | Ghi lỗi/review, không tạo điểm hoàn chỉnh hoặc kết luận âm tính |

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

### 9.1. Tập kiểm thử và phương pháp hiệu chỉnh đề xuất (Hải)

- **Tập dữ liệu:** Dùng mẫu H02 có URL chính thức, snapshot/hash, nhãn T03/T04, quote và metadata thời gian/geography; bổ sung trường hợp thiếu ngày, ngày sai/tương lai, provider, tuyển dụng, lịch sử, nhiều topic, tín hiệu trùng và lỗi Detection. Các ca còn `[!]` không ép thành nhãn chuẩn; báo cáo riêng và nhờ Tuyển review.
- **Nhãn kỳ vọng:** Người review xác nhận từng đầu vào, điểm thành phần và mức ưu tiên, không chỉ nhìn tổng. Tách mẫu dùng để chỉnh policy với mẫu đánh giá; cùng company/sự kiện tránh nằm ở hai tập khi sẽ làm lộ nội dung tương tự.
- **Kiểm tra số học:** Kiểm tra tổng và giới hạn từng thành phần, ranh giới band 39/40, 59/60, 79/80 và freshness 30/31, 60/61, 90/91, 180/181 sau khi quy ước ngày được chốt. Nhiều topic/keyword, rerun và bản trùng không tự tăng điểm.
- **Đánh giá nghiệp vụ:** Đo độ chính xác của nhóm ưu tiên cao theo đánh giá Tuyển, phân phối band theo qualification/demand_status và số provider/recruitment bị lọt cổng. Tách “điểm tính đúng policy” khỏi “policy xếp ưu tiên đúng nhu cầu”; đo thêm tín hiệu có giá trị bị lọc mất, không chỉ xem nhóm điểm cao.
- **Hiệu chỉnh:** So sánh cùng tập đánh giá với từng `scoring_version`; đề xuất thay đổi có ví dụ trước/sau, ảnh hưởng false positive/negative và số tín hiệu cần review. Trọng số, ngưỡng và chính sách loại trừ chỉ đổi sau khi Tuyển chốt.
- `[!]` **Hải & Tuyển:** Chưa có tập chấm điểm thực tế và báo cáo hiệu chỉnh trong lượt review này; tiếp tục H02/H06 và business QA. Chưa xác nhận trọng số/ngưỡng dự thảo đạt chất lượng nghiệm thu.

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

- [x] Rà soát tính nhất quán giữa điểm nhu cầu và bộ phân loại tại T03.
- [x] Rà soát sự phụ thuộc của điểm chủ đề vào T04.
- [x] Rà soát tính khả thi của việc chấm điểm và kiểm chứng bằng chứng.
- [x] Rà soát cách xử lý ngày đăng không xác định và dữ liệu thiếu.
- [x] Rà soát công thức tính điểm và các điều kiện loại trừ.
- [x] Đề xuất tập dữ liệu kiểm thử thủ công và phương pháp hiệu chỉnh.
- [x] Bổ sung nhận xét trực tiếp vào tài liệu T05 gốc.

**Phạm vi review:** Đã rà soát và bổ sung thiết kế đầu vào/chất lượng/scoring; chưa xác nhận trọng số, ngưỡng điểm hoặc báo cáo đánh giá thực tế đã được nghiệm thu.

**Các điểm `[!]` Hải ghi nhận trong T05:**

1. `[x]` **(Mục 4.1–4.2 – Tuyển)** Chọn điểm cụ thể trong các khoảng, mapping Topic Fit và các ca role/qualification/topic chưa chốt tại T03/T04.
2. `[x]` **(Mục 4.4 – Tuyển & Phước)** Quy ước tính tuổi theo ngày/múi giờ và xử lý ngày sai/tương lai.
3. `[x]` **(Mục 6.1 – Tuyển)** Điểm và điều kiện hợp lệ khi geography chưa xác minh; cách xử lý điểm cao của tín hiệu cũ/bối cảnh.
4. `[!]` **(Mục 8.2 – Dũng & Phước)** Lưu điểm thành phần, null/review, explanation, phiên bản đầu vào và lịch sử re-score.
5. `[!]` **(Mục 9.1 – Hải & Tuyển)** Hoàn thiện tập thực tế, đo chất lượng và phê duyệt trọng số/ngưỡng sau thử nghiệm.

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
| V1.0 | 16/12/2026 | Hải review đầu vào Detection, điều kiện hợp lệ, dữ liệu thiếu, ví dụ và phương pháp đánh giá | Chờ PIC chốt các điểm mở |
