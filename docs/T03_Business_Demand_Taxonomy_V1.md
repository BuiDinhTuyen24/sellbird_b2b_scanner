# T03 – BUSINESS DEMAND TAXONOMY
## Bộ phân loại nhu cầu đào tạo doanh nghiệp

| Document Information | Description |
|---|---|
| Project | Sellbird – B2B Training Demand Radar |
| Document ID | T03 |
| Version | V1.0 |
| Status | Business Owner Draft Completed – Pending Team Review |
| Business Owner / PIC | Bùi Đình Tuyển |
| Technical Contributors | Dũng, Phước, Hải |
| Created Date | 15/12/2026 |
| Reference | T01 – PRD; T02 – System Architecture & Data Flow |

---

# 1. PURPOSE – MỤC ĐÍCH

T03 xác định các quy tắc nghiệp vụ để Sellbird nhận diện và phân loại nhu cầu đào tạo của doanh nghiệp thông qua nội dung công khai trên website chính thức.

Tài liệu này giải quyết các câu hỏi:

1. Thế nào được coi là nhu cầu đào tạo doanh nghiệp?
2. Doanh nghiệp đang có ý định hoặc hoạt động gì liên quan đến đào tạo?
3. Nhu cầu đang ở giai đoạn nào?
4. Doanh nghiệp là bên mua, bên cung cấp hay bên hợp tác đào tạo?
5. Bằng chứng nào đủ để xác nhận một tín hiệu có giá trị?
6. Những trường hợp nào phải loại bỏ hoặc giữ trạng thái chưa xác định?

T03 là cơ sở nghiệp vụ cho:

- Demand Detection trong T02.
- Topic Mapping & Negative Rules trong T04.
- Scoring Framework trong T05.
- Data Requirements & KPI trong T06.

**Nguyên tắc quan trọng:** T03 định nghĩa ý nghĩa nghiệp vụ. Hải chịu trách nhiệm chuyển các định nghĩa này thành logic phân loại kỹ thuật, không tự thay đổi ý nghĩa nghiệp vụ nếu chưa có sự xác nhận của Business Owner.

# 2. BUSINESS DEFINITION – ĐỊNH NGHĨA NHU CẦU ĐÀO TẠO

## 2.1. Định nghĩa Business Training Demand

Business Training Demand là tín hiệu thể hiện một doanh nghiệp có nhu cầu, kế hoạch hoặc hoạt động liên quan đến việc đào tạo và phát triển năng lực nhân sự trong tổ chức, đối với các lĩnh vực Data, AI và công nghệ liên quan thuộc phạm vi sản phẩm của MCNA.

Sellbird cần nhận diện cả nhu cầu trực tiếp và tín hiệu tiềm năng, nhưng phải phân biệt rõ giá trị nghiệp vụ của từng loại.

## 2.2. Phân biệt hai khái niệm cốt lõi

**Training Activity:** Doanh nghiệp có hoạt động đào tạo, tổ chức workshop, nâng cao kỹ năng hoặc phát triển năng lực nhân sự.

**External Training Demand:** Doanh nghiệp có nhu cầu tìm kiếm, thuê hoặc hợp tác với một đơn vị, chuyên gia hoặc đối tác bên ngoài để cung cấp dịch vụ đào tạo.

External Training Demand là nhóm tín hiệu có giá trị thương mại trực tiếp nhất đối với mục tiêu B2B của MCNA.

Không được mặc định mọi Training Activity đều là External Training Demand.

## 2.3. Phạm vi nhu cầu Sellbird cần nhận diện

| Nhóm | Mô tả | Mức độ giá trị nghiệp vụ |
|---|---|---|
| External Training Demand | Tìm kiếm đơn vị, chuyên gia hoặc đối tác đào tạo bên ngoài | Trực tiếp |
| Internal Training Need | Có nhu cầu đào tạo nhân sự nội bộ nhưng chưa rõ có thuê bên ngoài hay không | Tiềm năng |
| Training Activity | Đang tổ chức hoặc triển khai hoạt động đào tạo | Tham khảo |
| Trainer/Expert Recruitment | Tuyển dụng trainer hoặc chuyên gia để phục vụ đào tạo | Cần phân biệt |
| Technology Adoption | Đang triển khai hoặc ứng dụng công nghệ mới | Tín hiệu gián tiếp |
| Non-training Activity | Không thể hiện hoạt động hoặc nhu cầu đào tạo phù hợp | Loại bỏ |

## 2.4. Nguyên tắc xác định nhu cầu

Một tín hiệu chỉ được coi là nhu cầu đào tạo trực tiếp khi nội dung có bằng chứng về ít nhất một trong các yếu tố:

- Doanh nghiệp đang tìm kiếm đơn vị cung cấp dịch vụ đào tạo.
- Doanh nghiệp muốn thuê chuyên gia hoặc giảng viên bên ngoài để đào tạo nhân sự.
- Doanh nghiệp đang tìm kiếm đối tác hợp tác triển khai chương trình đào tạo.
- Doanh nghiệp thể hiện rõ nhu cầu mua hoặc sử dụng dịch vụ đào tạo.

Nếu chỉ thể hiện mong muốn nâng cao kỹ năng hoặc triển khai công nghệ mà không có bằng chứng thuê bên ngoài, tín hiệu phải được phân loại là nhu cầu nội bộ hoặc tín hiệu gián tiếp.

# 3. DEMAND INTENT – PHÂN LOẠI Ý ĐỊNH

Intent trả lời câu hỏi: **Doanh nghiệp đang muốn làm gì?**

Đề xuất và chốt 6 nhóm Intent nghiệp vụ.

## 3.1. looking_for_provider

**Tìm kiếm đơn vị cung cấp dịch vụ đào tạo bên ngoài.**

Định nghĩa: Doanh nghiệp thể hiện nhu cầu tìm kiếm, lựa chọn hoặc hợp tác với một tổ chức/cá nhân bên ngoài để đào tạo nhân sự.

Ví dụ:

- "Chúng tôi đang tìm kiếm đối tác đào tạo Power BI cho đội ngũ nhân viên."
- "Cần đơn vị tổ chức khóa học AI ứng dụng cho doanh nghiệp."
- "Looking for a corporate training provider to deliver an advanced SQL course for our analytics team."
- "We are seeking an external partner to train our employees in Generative AI."

Điều kiện nhận diện:

- Có đối tượng được đào tạo hoặc mục đích đào tạo tương đối rõ.
- Có bằng chứng tìm kiếm hoặc mong muốn sử dụng nguồn lực đào tạo bên ngoài.
- Nội dung phải thể hiện vai trò của doanh nghiệp là bên có nhu cầu, không phải bên bán khóa học.

Đây là Intent ưu tiên cao nhất về mặt giá trị thương mại.

## 3.2. internal_training

**Nhu cầu đào tạo nhân sự nội bộ.**

Định nghĩa: Doanh nghiệp xác định cần đào tạo, nâng cao kỹ năng hoặc phát triển năng lực nhân sự, nhưng chưa thể hiện rõ việc thuê đơn vị đào tạo bên ngoài.

Ví dụ:

- "Công ty dự kiến tổ chức đào tạo Python cho nhân viên phòng Data."
- "We plan to upskill our internal team in data analytics."
- "Our employees need additional training in AI tools."

Không tự động phân loại thành looking_for_provider nếu không có bằng chứng về nhu cầu sử dụng đối tác bên ngoài.

## 3.3. hiring_trainer_expert

**Tuyển dụng giảng viên, trainer hoặc chuyên gia phục vụ đào tạo.**

Định nghĩa: Doanh nghiệp đang tìm nhân sự có chuyên môn để giảng dạy, huấn luyện hoặc đào tạo cho tổ chức.

Ví dụ:

- "Tuyển chuyên gia AI Trainer để đào tạo nội bộ."
- "Hiring a corporate Power BI trainer."
- "Seeking an experienced instructor to deliver Python training."

Phải phân biệt:

- Tuyển trainer làm nhân viên nội bộ: nhu cầu tuyển dụng.
- Thuê trainer bên ngoài theo hợp đồng: có thể là looking_for_provider.
- Tuyển chuyên gia không liên quan đến đào tạo: không thuộc Intent này.

## 3.4. workshop_event

**Tổ chức workshop, seminar hoặc sự kiện đào tạo.**

Định nghĩa: Doanh nghiệp có kế hoạch hoặc đang triển khai workshop, seminar, bootcamp hoặc sự kiện chia sẻ kiến thức liên quan đến Data/AI.

Ví dụ:

- "Công ty tổ chức workshop ứng dụng AI trong hoạt động kinh doanh."
- "We are organizing an internal AI workshop for our employees."
- "The company will host a Power BI training session next month."

Cần xác định đối tượng tham gia:

- Nhân viên nội bộ.
- Khách hàng.
- Đối tác.
- Cộng đồng bên ngoài.

Workshop nội bộ có thể là tín hiệu đào tạo. Workshop dành cho cộng đồng hoặc khách hàng không mặc định là nhu cầu mua dịch vụ đào tạo.

## 3.5. technology_adoption

**Triển khai hoặc ứng dụng công nghệ mới.**

Định nghĩa: Doanh nghiệp có hoạt động chuyển đổi số, triển khai AI, Data Analytics, Cloud, Automation hoặc công nghệ liên quan.

Ví dụ:

- "Công ty đang triển khai hệ thống phân tích dữ liệu tập trung."
- "We are adopting Generative AI across business operations."
- "The company is implementing a new enterprise data platform."

Đây chỉ là tín hiệu gián tiếp về khả năng phát sinh nhu cầu đào tạo.

Không được suy luận rằng doanh nghiệp triển khai AI thì chắc chắn cần đào tạo AI.

## 3.6. not_training_demand

**Không phải nhu cầu đào tạo doanh nghiệp.**

Định nghĩa: Nội dung không thể hiện nhu cầu hoặc hoạt động đào tạo phù hợp với mục tiêu của Sellbird.

Ví dụ:

- Doanh nghiệp bán khóa học Data/AI cho khách hàng.
- Doanh nghiệp quảng cáo sản phẩm AI.
- Doanh nghiệp tuyển Data Analyst nhưng không đề cập đến đào tạo.
- Bài viết giới thiệu công nghệ mới nhưng không liên quan đến phát triển năng lực nhân sự.
- Nội dung chỉ đề cập đến đào tạo trong ngữ cảnh không liên quan.

Nhóm này bao gồm cả nội dung từ nhà cung cấp đào tạo nhằm tránh nhầm lẫn giữa bên bán và bên mua.

## 3.7. Chuyển Intent thành logic phân loại (Hải)

Giữ nguyên sáu mã Intent tại mục 3.1–3.6. Logic phân loại nhận từng hoạt động có evidence riêng; không gán một Intent duy nhất cho toàn trang hoặc toàn doanh nghiệp.

| Intent | Điều kiện cần kiểm tra trong nội dung | Trường hợp dễ nhầm |
|---|---|---|
| `looking_for_provider` | Có hành động tìm/thuê đơn vị hoặc chuyên gia bên ngoài phục vụ đào tạo và xác định bên có nhu cầu | Lời quảng cáo của provider, lời mời cùng tổ chức sự kiện chưa chứng minh mua dịch vụ |
| `internal_training` | Có nhu cầu/kế hoạch phát triển năng lực nhân sự nội bộ; chưa có bằng chứng thuê bên ngoài | Hoạt động đào tạo đã hoàn thành không chứng minh đang tìm provider mới |
| `hiring_trainer_expert` | Công việc có nhiệm vụ giảng dạy/đào tạo; kiểm tra là tuyển nhân viên hay thuê dịch vụ | “AI trainer” có thể là người gán nhãn/huấn luyện mô hình, không đào tạo con người |
| `workshop_event` | Có hoạt động chia sẻ/đào tạo; cần kiểm tra đối tượng tham dự và mục đích | Sự kiện quảng bá cho khách hàng không mặc định là buyer demand |
| `technology_adoption` | Doanh nghiệp thực sự triển khai/ứng dụng công nghệ thuộc phạm vi, chưa có evidence về đào tạo | Tin giới thiệu sản phẩm hoặc bài phân tích công nghệ chung không chứng minh doanh nghiệp đang ứng dụng |
| `not_training_demand` | Đã đọc được nội dung và có căn cứ loại trừ theo T03/T04 | Không dùng nhãn này cho lỗi tải trang, lỗi AI, nội dung chưa xử lý hoặc thiếu ngữ cảnh |

- **Thứ tự xử lý:** Tách hoạt động và chủ thể → nhận diện hành động → xác định role → gán intent → xác định status và qualification → kiểm tra topic/evidence. Nếu có bằng chứng rõ về thuê bên ngoài, áp dụng Rule 01; không ưu tiên nhãn chỉ vì từ khóa xuất hiện trước.
- **Một hoạt động nhiều cách diễn đạt:** Thông báo workshop đồng thời tìm đơn vị đào tạo bên ngoài được xét theo Rule 01, không nhân bản cùng hoạt động thành hai lead. Hai hoạt động riêng biệt trên một trang giữ evidence và nhãn riêng.
- **Hybrid:** Rules nhận diện ứng viên và điều kiện rõ ràng; AI hỗ trợ ngữ cảnh còn khó nếu được duyệt. Cả hai phải qua cùng kiểm tra evidence và tính nhất quán. `page_type`, ngành nghề và confidence chỉ hỗ trợ; không thay bằng chứng về người mua, đối tượng học hoặc việc thuê bên ngoài.
- **Không ép Intent:** Sáu Intent chưa có giá trị `unknown`. Nếu không đủ dữ liệu gán một trong sáu mã, giữ kết quả xử lý/review theo contract T02, chưa phát hành signal hợp lệ; không dùng `not_training_demand` thay cho “chưa biết”.

# 4. DEMAND STATUS – TRẠNG THÁI NHU CẦU

Status trả lời câu hỏi: **Nhu cầu hoặc hoạt động đào tạo đang ở giai đoạn nào?**

| Status | Định nghĩa | Ví dụ |
|---|---|---|
| confirmed | Có bằng chứng rõ ràng về nhu cầu hoặc kế hoạch đào tạo | Đang tìm đối tác đào tạo |
| planned | Có kế hoạch đào tạo trong tương lai | Dự kiến tổ chức khóa học quý tới |
| ongoing | Hoạt động đào tạo đang diễn ra | Đang triển khai chương trình đào tạo |
| completed | Hoạt động đào tạo đã kết thúc | Đã hoàn thành chương trình training |
| uncertain | Có tín hiệu liên quan nhưng chưa đủ bằng chứng xác định | Đang ứng dụng AI nhưng không nhắc đến đào tạo |
| unknown | Không đủ thông tin để xác định trạng thái | Nội dung không nêu thời điểm hoặc tiến độ |

Quy tắc:

1. `confirmed` không có nghĩa là doanh nghiệp đã ký hợp đồng.
2. `planned` phải có bằng chứng về kế hoạch cụ thể.
3. `ongoing` và `completed` mô tả hoạt động đào tạo, không mặc định là cơ hội bán hàng mới.
4. `uncertain` dành cho trường hợp có tín hiệu liên quan nhưng chưa đủ bằng chứng.
5. `unknown` dành cho trường hợp không thể xác định trạng thái từ nội dung thu thập.

### Biểu diễn Status trong classifier (Hải)

- Trong output kỹ thuật dùng tên `demand_status`, ánh xạ nguyên giá trị `status` của T03 theo contract T02. `processing_status=classified` chỉ có nghĩa đã xử lý hợp lệ, không đồng nghĩa `demand_status=confirmed` hoặc `qualification=direct_demand`.
- `uncertain` dùng khi có tín hiệu liên quan nhưng căn cứ về nhu cầu còn yếu; `unknown` dùng khi nguồn không cung cấp đủ thông tin để xác định giai đoạn. Thiếu ngày đăng giữ `published_at=null`, không tự động biến hoạt động thành `planned` hoặc `confirmed`.
- `[x]` **Tuyển – ưu tiên khi Status chồng lấn:** Nội dung “đang tìm đơn vị để đào tạo quý tới” vừa có evidence nhu cầu rõ (`confirmed`) vừa có kế hoạch tương lai (`planned`). Đề xuất ưu tiên giai đoạn được mô tả cụ thể (`planned`/`ongoing`/`completed`), dùng `confirmed` khi rõ nhu cầu nhưng không có giai đoạn cụ thể hơn; cần Tuyển xác nhận trước khi đưa thành rule/nhãn chuẩn đánh giá. Khi chưa chốt, giữ ứng viên cần review, không tự quyết nhãn chuẩn cho ca này.
- Quy tắc:
  1. Nếu có nhiều chương trình khác nhau → tách thành các signal riêng.
  2. Nếu cùng một chương trình có nhiều trạng thái → lấy trạng thái mới nhất theo mốc thời gian được nêu rõ.
  3. Nếu không xác định được trình tự → chọn trạng thái có bằng chứng rõ ràng nhất; nếu vẫn không đủ căn cứ thì dùng uncertain.
  4. Không lấy trạng thái completed của chương trình cũ để áp cho chương trình mới.

# 5. BUSINESS ROLE – VAI TRÒ CỦA DOANH NGHIỆP

Role trả lời câu hỏi: **Doanh nghiệp đang đóng vai trò gì trong hoạt động đào tạo được đề cập?**

| Role | Ý nghĩa | Cách xử lý |
|---|---|---|
| buyer | Doanh nghiệp có nhu cầu sử dụng dịch vụ đào tạo | Đối tượng mục tiêu |
| provider | Doanh nghiệp cung cấp dịch vụ đào tạo cho bên khác | Không xem hoạt động này là buyer demand |
| partner | Doanh nghiệp tìm kiếm đối tác cùng tổ chức hoặc triển khai hoạt động đào tạo | Cần xem xét |
| employer | Doanh nghiệp tuyển trainer/chuyên gia làm nhân sự nội bộ | Phân biệt với buyer |
| unknown | Chưa xác định được vai trò | Cần thêm bằng chứng |

Quy tắc:

- Role được xác định theo từng tín hiệu, không gán cố định cho toàn bộ doanh nghiệp.
- Một doanh nghiệp có thể vừa là provider vừa là buyer trong những hoạt động khác nhau.
- Không mặc định provider là khách hàng mục tiêu chỉ vì họ hoạt động trong ngành đào tạo.
- Nếu doanh nghiệp tìm đối tác để thuê đào tạo cho nhân viên, role là buyer; nếu cùng tổ chức một chương trình đào tạo với đối tác, có thể là partner.

# 6. DEMAND QUALIFICATION – PHÂN LOẠI GIÁ TRỊ NGHIỆP VỤ

Để tránh nhầm lẫn giữa Intent và mức độ tiềm năng thương mại, T03 quy định thêm bốn nhóm đánh giá nghiệp vụ.

| Qualification | Ý nghĩa | Ví dụ |
|---|---|---|
| direct_demand | Có nhu cầu thuê hoặc sử dụng dịch vụ đào tạo bên ngoài | Tìm đơn vị đào tạo Power BI |
| potential_demand | Có nhu cầu đào tạo nội bộ nhưng chưa rõ phương án cung cấp | Muốn nâng cao kỹ năng AI cho nhân viên |
| contextual_signal | Có tín hiệu gián tiếp liên quan đến khả năng phát sinh nhu cầu | Đang triển khai AI trên toàn doanh nghiệp |
| excluded | Không thuộc nhu cầu đào tạo mục tiêu | Công ty bán khóa học AI |

Quy tắc gán:

- `looking_for_provider` với bằng chứng phù hợp → `direct_demand`.
- `internal_training` → `potential_demand`.
- `technology_adoption` → `contextual_signal`.
- `not_training_demand` → `excluded`.
- `hiring_trainer_expert` và `workshop_event` phải căn cứ vai trò, mục đích và bằng chứng cụ thể trước khi gán qualification.

Qualification không thay thế Intent, Status hoặc Business Role. Đây là một chiều đánh giá riêng để phân biệt giá trị nghiệp vụ.

### Kiểm tra tính nhất quán nhãn (Hải)

- `direct_demand` cần evidence về thuê/mua dịch vụ đào tạo bên ngoài và vai trò phù hợp; không suy ra từ `confirmed`, confidence cao hoặc tổng điểm cao.
- `business_role` gán theo từng hoạt động; chưa rõ người mua/người bán thì giữ `unknown` và cần review. Không loại cả doanh nghiệp chỉ vì một hoạt động có role `provider`.
- `qualification` giữ bốn mã hiện có, không tự thêm `unknown` hoặc dùng `excluded` để biểu diễn thiếu thông tin. Nếu chưa đủ cơ sở chọn qualification, giữ ứng viên ở kết quả review, chưa ghi vào danh sách signal hợp lệ.
- `[x]` **Tuyển – qualification của tuyển trainer/workshop:** Mục 6 yêu cầu đánh giá theo vai trò và mục đích nhưng chưa quy định đầy đủ kết quả cho trainer tuyển nội bộ (`employer`) hoặc workshop chưa rõ audience. Đề xuất chưa cho phép `direct_demand` khi thiếu evidence thuê bên ngoài; cần Tuyển chốt bảng qualification cho các ca này trước khi tạo nhãn chuẩn và tự động scoring.
  Chốt: 
- workshop_event.
- Nếu chưa rõ workshop dành cho nhân viên nội bộ hay khách hàng/cộng đồng → contextual_signal.
- Nếu xác nhận workshop phục vụ đào tạo nội bộ → xem xét potential_demand.
- Nếu có bằng chứng tìm đơn vị đào tạo bên ngoài → direct_demand.
# 7. POSITIVE EXAMPLES – TRƯỜNG HỢP CÓ GIÁ TRỊ

| Nội dung công khai | Intent | Status | Role | Qualification |
|---|---|---|---|---|
| Tìm đơn vị đào tạo SQL cho 30 nhân viên | looking_for_provider | confirmed | buyer | direct_demand |
| Dự kiến tổ chức khóa học Python nội bộ trong quý tới | internal_training | planned | buyer | potential_demand |
| Tìm chuyên gia bên ngoài đào tạo GenAI | looking_for_provider | confirmed | buyer | direct_demand |
| Đang triển khai chương trình nâng cao năng lực Data cho nhân viên | internal_training | ongoing | buyer | potential_demand |
| Tổ chức workshop Power BI cho đội ngũ phân tích nội bộ | workshop_event | planned | buyer | potential_demand |
| Tìm đối tác cùng triển khai chương trình đào tạo AI | looking_for_provider | confirmed | buyer | direct_demand |

- `[x]` **Tuyển – ví dụ hợp tác ở dòng cuối:** “Cùng triển khai” chưa phân biệt thuê dịch vụ cho nhân viên với cùng tổ chức chương trình. Theo mục 5, có thể là `partner`; đề xuất chỉ giữ bộ nhãn buyer/direct khi bổ sung bằng chứng thuê đào tạo cho nhân sự. Chờ Tuyển xác nhận cách sửa ví dụ; chưa dùng dòng này làm nhãn chuẩn H02.
  Xác nhận
1. buyer: Có bằng chứng doanh nghiệp mua, tìm kiếm hoặc đặt hàng dịch vụ đào tạo.
2. provider: Có bằng chứng doanh nghiệp cung cấp dịch vụ đào tạo.
3. partner: Có bằng chứng hai bên cùng hợp tác, đồng tổ chức hoặc đồng triển khai.
4. Không mặc định bên đăng bài là buyer.
5. Nếu chỉ nói “phối hợp triển khai” mà không rõ vai trò từng bên → unknown, không tự suy diễn.
# 8. NEGATIVE EXAMPLES – TRƯỜNG HỢP KHÔNG PHẢI NHU CẦU

| Nội dung công khai | Intent | Lý do |
|---|---|---|
| Công ty tuyển Data Analyst | not_training_demand | Tuyển dụng không đồng nghĩa với nhu cầu đào tạo |
| Công ty giới thiệu sản phẩm AI mới | not_training_demand | Không có bằng chứng về đào tạo |
| Trung tâm đăng bán khóa học Python | not_training_demand | Bên cung cấp dịch vụ đào tạo |
| Công ty triển khai hệ thống ERP | not_training_demand | Chưa có tín hiệu về nhu cầu đào tạo |
| Bài viết chia sẻ kiến thức AI chung | not_training_demand | Không thể hiện nhu cầu từ doanh nghiệp |
| Công ty tổ chức khóa học bán cho khách hàng | not_training_demand | Hoạt động kinh doanh đào tạo, không phải nhu cầu mua |

# 9. AMBIGUOUS CASES – TRƯỜNG HỢP CHƯA RÕ

| Tình huống | Vấn đề | Hướng xử lý |
|---|---|---|
| Công ty đang chuyển đổi số | Chưa rõ có nhu cầu đào tạo không | technology_adoption |
| Công ty tuyển AI Engineer | Không biết có nhu cầu đào tạo nhân viên không | Chưa xác nhận training demand |
| Công ty tổ chức workshop AI | Chưa rõ dành cho nội bộ hay khách hàng | workshop_event, cần xác định audience |
| Công ty tuyển AI Trainer | Chưa rõ là tuyển nội bộ hay thuê dịch vụ | hiring_trainer_expert |
| Công ty có chương trình đào tạo nhưng không rõ đối tượng | Chưa xác định buyer/provider | Role = unknown |
| Công ty đề cập đến nhu cầu đào tạo từ nhiều năm trước | Có thể đã hết hiệu lực | Đánh giá freshness |

Nguyên tắc: Nếu không đủ bằng chứng, hệ thống phải giữ trạng thái chưa xác định thay vì tự động kết luận doanh nghiệp có nhu cầu mua dịch vụ.

## 9.1. Các ca kiểm tra phân loại đề xuất (Hải)

Các câu dưới đây là ví dụ synthetic để kiểm tra logic, không thay thế mẫu website có URL và nhãn được review trong H02.

| Nội dung minh họa | Phân loại/hướng xử lý theo baseline | Lỗi cần tránh |
|---|---|---|
| “Tìm đơn vị bên ngoài đào tạo Power BI cho 30 nhân viên.” | `looking_for_provider`, `confirmed`, `buyer`, `direct_demand`; topic theo T04 | Chỉ gán topic mà bỏ qua evidence mua dịch vụ |
| “Dự kiến đào tạo Python nội bộ vào quý tới.” | `internal_training`, `planned`, `buyer`, `potential_demand` | Tự suy ra thuê bên ngoài |
| “Đã hoàn thành đào tạo SQL cho nhân viên năm ngoái.” | Hoạt động nội bộ, `completed`; không chứng minh nhu cầu mua mới | Dùng ngày crawl để làm hoạt động cũ thành mới |
| “Trung tâm mở bán khóa AI cho doanh nghiệp.” | `not_training_demand`, `provider`, `excluded`; status theo thông tin thực có | Nhầm provider thành buyer |
| “Công ty đang triển khai GenAI trong vận hành.” | `technology_adoption`, `contextual_signal`; status nhu cầu `uncertain`, role chưa rõ thì `unknown` | Lấy “đang triển khai” làm `ongoing` của một khóa đào tạo không tồn tại |
| “Tuyển AI Trainer để gán nhãn và đánh giá phản hồi mô hình.” | Không chứng minh đào tạo con người; không gán `hiring_trainer_expert` chỉ từ tên vị trí | Nhầm huấn luyện mô hình với đào tạo nhân viên |
| “Tổ chức workshop AI”, không rõ đối tượng | Có thể nhận diện `workshop_event`; role/qualification chưa rõ thì giữ review | Ép thành buyer/direct để đủ schema |
| Trang chỉ có link PDF mời thầu, chưa đọc nội dung | Lưu URL/metadata, chưa có bằng chứng nội dung để phân loại | Dùng tên file thay toàn bộ thông báo |
| Một trang có chương trình bán khóa học và nhu cầu đào tạo nhân viên riêng | Tách hai hoạt động, kiểm tra role/evidence độc lập | Loại toàn trang vì có provider promotion |

- **Đánh giá Positive/Negative hiện có:** Các ví dụ tìm provider, đào tạo nội bộ, tuyển dụng thông thường và quảng bá khóa học có thể chuyển thành ca kiểm tra. Nhãn còn phụ thuộc ngữ cảnh phải giữ review; không coi mọi dòng ví dụ là ground truth đã được cả team chốt.
- `[x]` **Tuyển – giới hạn `technology_adoption`:** Ví dụ ERP tại mục 8 là `not_training_demand`, trong khi mục 3.5 và Rule 05 cho phép giữ triển khai công nghệ là tín hiệu bối cảnh. Cần Tuyển xác nhận ranh giới nội dung ERP ngoài phạm vi và triển khai công nghệ thuộc phạm vi T04; không tự đổi baseline hoặc dùng ví dụ này làm nhãn chuẩn khi thiếu ngữ cảnh.
1. Chỉ đề cập triển khai ERP, CRM, phần mềm quản trị hoặc chuyển đổi số nói chung → excluded.
2. Có đề cập triển khai công nghệ kèm nhu cầu nâng cao kỹ năng, đào tạo nhân sự Data/AI → contextual_signal hoặc qualification phù hợp hơn nếu có nhu cầu đào tạo rõ.
3. Có bằng chứng tìm kiếm đơn vị đào tạo Data/AI → direct_demand.
4. Không coi việc ứng dụng ERP đơn thuần là tín hiệu nhu cầu đào tạo.
# 10. EVIDENCE REQUIREMENTS – YÊU CẦU BẰNG CHỨNG

Mọi tín hiệu được phân loại cần có bằng chứng truy xuất được.

Các trường thông tin nghiệp vụ tối thiểu:

| Field | Ý nghĩa |
|---|---|
| evidence_text | Đoạn nội dung nguyên văn hỗ trợ kết luận |
| source_url | URL trang website chứa bằng chứng |
| page_title | Tiêu đề trang |
| published_at | Ngày đăng nếu có |
| detected_at | Thời điểm hệ thống phát hiện |
| intent | Nhãn ý định |
| status | Trạng thái nhu cầu |
| business_role | Vai trò doanh nghiệp |
| qualification | Giá trị nghiệp vụ |
| topic | Chủ đề đào tạo được đề cập |

Nguyên tắc:

1. Evidence phải được trích từ nội dung thực tế đã thu thập.
2. Không tự tạo hoặc diễn giải thành câu trích dẫn không tồn tại.
3. Không dùng thông tin ở trang khác làm bằng chứng trực tiếp nếu không có liên kết rõ ràng.
4. Nếu không tìm được bằng chứng đủ mạnh, không được gán nhãn nhu cầu đã xác nhận.
5. Mỗi kết luận cần truy ngược được về website và nội dung nguồn.
6. Nếu nội dung chỉ cung cấp tín hiệu gián tiếp, Evidence phải thể hiện đúng tín hiệu đó, không được biến thành bằng chứng về nhu cầu thuê đào tạo.

## 10.1. Đánh giá kỹ thuật từ Crawler & Content Processing (Phước)

- **Khả năng thu thập các loại nội dung trong T03:** Các nhóm trang HTML công khai (`/tin-tuc`, `/dao-tao`, `/hoc-vien`, `/su-kien`, `/tuyen-dung`, `/hop-tac`, `/moi-thau`) đều thu thập được qua bounded HTTP crawler theo thiết kế tại T02.
- **Trích xuất `evidence_text` nguyên văn:** Khả thi khi Content Processing làm sạch HTML nhưng giữ nguyên cấu trúc đoạn văn (`paragraphs`) và chuẩn hóa Unicode NFC. Classifier có thể kiểm chứng trực tiếp chuỗi `evidence_text` tồn tại nguyên văn trong `clean_text` (không tự diễn giải).
- **Khả năng lấy `page_title` và `published_at`:**
  - `page_title`: trích xuất ổn định từ `<title>`, `og:title` hoặc `<h1>` (`_page_title`).
  - `published_at`: trích xuất theo thứ tự JSON-LD (`datePublished`) → `<meta>` (`article:published_time`, `pubdate`) → `<time>` → mẫu ngày trong URL/nội dung (`_page_date`). Tuyệt đối **không** dùng `fetched_at` hoặc ngày cập nhật (`og:updated_time`) thay cho `published_at`; các trang tĩnh (như Giới thiệu, Học viện) không có ngày đăng sẽ trả về `null`.
- **Trường hợp nội dung thiếu ngữ cảnh:** Với trang chỉ có tiêu đề ngắn, banner hoặc danh sách tiêu đề tin mà không có đoạn mô tả đầy đủ, Content Processing gắn cờ nội dung ngắn/thiếu ngữ cảnh (`low_context`) để Classifier giữ trạng thái `uncertain` hoặc `unknown` theo Rule 09.
- **Trang có nhiều nội dung đào tạo khác nhau (1 trang → nhiều tín hiệu):** Giữ tách biệt `website_page` và `training_signal`; Content Processing giữ nguyên ranh giới heading/đoạn văn để Classifier trích xuất nhiều tín hiệu độc lập từ cùng một trang, mỗi tín hiệu giữ `evidence_text` riêng nhưng cùng liên kết về một `page_id` và `source_url`.
- **Duy trì liên kết giữa tín hiệu và trang nguồn:** Mọi tín hiệu đều lưu kèm `company_id`, `page_id`, `source_url` (`canonical_url`), `content_hash` và `fetched_at` để truy ngược chính xác tới trang nguồn và phiên bản nội dung tại thời điểm phát hiện.
- **Giới hạn của Crawler ảnh hưởng đến phân loại:**
  - Website SPA render hoàn toàn bằng JavaScript có thể trả về HTML rỗng nếu MVP chỉ dùng HTTP tĩnh (gắn cờ `js_rendered_skipped`).
  - Nội dung workshop/thông báo mời thầu chỉ đăng dưới dạng ảnh poster hoặc file PDF đính kèm chưa trích xuất được văn bản trong MVP.
  - Trang sau màn hình đăng nhập, Cloudflare hoặc CAPTCHA bị bỏ qua theo nguyên tắc chỉ thu thập nội dung công khai.
  - Giới hạn `15–20` trang/domain có thể bỏ sót bài viết cũ nằm sâu trong phân trang khi website không có `sitemap.xml`.

**Điểm `[!]` cần team xác nhận trong T03:**
- `[x]` **(Tuyển & Hải):** Độ dài đề xuất cho `evidence_text` (ví dụ 1–3 câu hoặc 1 đoạn văn kèm tiêu đề mục `section_heading`) để đủ ngữ cảnh kiểm chứng mà không lưu quá dài. **Tuyển xác nhận**
- `[x]` **(Hải):** Xác nhận dùng `clean_text`, `paragraphs`, `section_heading` và `chunks` kèm offsets từ `ProcessedPage` theo T02. `section_heading` hiện chỉ là một tiêu đề trang, không bảo đảm heading riêng cho từng đoạn; dùng làm ngữ cảnh, không tự biến thành quote.

## 10.2. Xác thực Evidence và biểu diễn đầu ra (Hải)

- **Khả thi với contract hiện có:** Kiểm tra `evidence_text` nguyên văn trên `clean_text` đúng `page_id`/`content_hash`; offsets cấp trang phải trỏ đúng chuỗi và vùng chunk tham chiếu. Nội dung chuẩn hóa Unicode/khoảng trắng trước khi tính hash, không tiếp tục chuẩn hóa quote theo cách khác rồi bỏ qua sai lệch.
- **Giữ đủ ngữ cảnh:** Áp dụng quy ước 1–3 câu hoặc một đoạn văn Tuyển đã xác nhận. Evidence cần giữ chủ thể, người học, hành động và các yếu tố phủ định/thời gian có ảnh hưởng. Khi ranh giới chunk làm mất ngữ cảnh, giữ review thay vì ghép câu không liên tục thành quote.
- **Phân biệt lỗi với thiếu thông tin nghiệp vụ:** Quote sai, sai schema, refusal hoặc timeout là lỗi xử lý kỹ thuật; không biến thành `demand_status=uncertain` hoặc `not_training_demand`. Nội dung đọc thành công nhưng còn mơ hồ dùng nhãn nghiệp vụ và trạng thái review phù hợp.
- **Cấu trúc đầu ra:** Dùng JSON contract tại T02 mục 3.5, không định nghĩa một schema khác trong T03. Mapping các chiều nghiệp vụ như sau:

| T03 | Trường output T02 | Quy tắc |
|---|---|---|
| Demand Intent | `intent` | Sáu mã tại mục 3; không tự thêm intent |
| Demand Status | `demand_status` | Sáu giá trị tại mục 4; độc lập với tiến độ xử lý |
| Business Role | `business_role` | Năm giá trị tại mục 5; gán theo từng hoạt động |
| Qualification | `qualification` | Bốn giá trị tại mục 6; thiếu căn cứ giữ ứng viên review |
| Topic | `topics` | Mảng mã T04; cùng hoạt động nhiều topic không thành nhiều lead |
| Evidence | `evidence_text`, `evidence_start`, `evidence_end`, `chunk_indexes` | Nguyên văn và truy ngược được về nội dung nguồn |
| Chất lượng xử lý | `processing_status`, `review_status`, `review_reasons` | Theo T02; không thay thế hoặc sửa nhãn nghiệp vụ |

- **Kiểm tra H05/H06:** Có ca quote mismatch, sai vị trí với câu lặp lại, nội dung phủ định, nhiều hoạt động trên cùng trang, lịch sử đào tạo và chunk bị cắt. Đánh giá lỗi từng chiều intent/status/role/qualification, ngoài việc kiểm tra quote tồn tại; confidence và ngưỡng review theo T02, chờ dữ liệu thực nghiệm trước khi Tuyển chốt.

# 11. BUSINESS DECISION RULES – QUY TẮC NGHIỆP VỤ

Các quy tắc dưới đây là baseline nghiệp vụ do Business Owner đề xuất và chịu trách nhiệm.

**Rule 01 – External demand priority**

Nếu doanh nghiệp thể hiện rõ nhu cầu tìm kiếm đơn vị đào tạo, chuyên gia hoặc đối tác đào tạo bên ngoài, ưu tiên `looking_for_provider`.

**Rule 02 – Training activity is not always buying demand**

Hoạt động đào tạo đang diễn ra không mặc định là cơ hội bán dịch vụ đào tạo.

**Rule 03 – Hiring is not training demand**

Tin tuyển dụng Data/AI hoặc trainer không tự động được xem là nhu cầu mua dịch vụ đào tạo.

**Rule 04 – Provider exclusion**

Nếu doanh nghiệp đang bán hoặc cung cấp dịch vụ đào tạo cho khách hàng, không phân loại hoạt động đó thành nhu cầu mua dịch vụ.

**Rule 05 – Technology adoption is indirect**

Triển khai AI, Data hoặc công nghệ mới chỉ là tín hiệu gián tiếp, không được xác nhận thành nhu cầu đào tạo nếu thiếu bằng chứng.

**Rule 06 – Evidence-based classification**

Mọi kết luận phải dựa trên nội dung thực tế, không suy diễn từ ngành nghề, quy mô hoặc danh tiếng doanh nghiệp.

**Rule 07 – Time sensitivity**

Thông tin cũ cần được phân biệt với nhu cầu hiện tại. Quy tắc freshness và thời hạn xử lý sẽ được cụ thể hóa tại T05.

**Rule 08 – Signal-level classification**

Không gán một Intent hoặc Status duy nhất cho toàn bộ doanh nghiệp. Mỗi tín hiệu đào tạo cần được phân loại riêng.

**Rule 09 – No forced classification**

Nếu không đủ dữ liệu để kết luận, sử dụng `uncertain` hoặc `unknown` thay vì ép vào nhóm direct demand.

**Rule 10 – Buyer/provider context**

Một doanh nghiệp có thể là buyer trong một tín hiệu và provider trong tín hiệu khác. Không loại bỏ toàn bộ doanh nghiệp chỉ vì họ có hoạt động kinh doanh đào tạo.

# 12. RELATIONSHIP WITH OTHER DOCUMENTS

| Tài liệu | Mối liên hệ |
|---|---|
| T01 – PRD | T03 tuân thủ phạm vi sản phẩm đã được thống nhất |
| T02 – Architecture & Data Flow | T03 cung cấp định nghĩa nghiệp vụ cho Demand Detection |
| T04 – Topic Mapping & Negative Rules | T03 xác định bản chất nhu cầu; T04 chuẩn hóa chủ đề và xây dựng quy tắc loại trừ |
| T05 – Scoring Framework | T03 cung cấp Intent, Status, Role và Qualification để đánh giá tín hiệu |
| T06 – Data Requirements & KPI | T03 cung cấp các trường nghiệp vụ cần được lưu trữ và đánh giá |

# 13. BUSINESS OWNER DECISIONS – QUYẾT ĐỊNH NGHIỆP VỤ 

Các quyết định dưới đây là baseline nghiệp vụ của T03 V1.0, được xác lập trước khi team review.

| ID | Quyết định | Baseline |
|---|---|---|
| D03-01 | Phạm vi nhu cầu | Bao gồm External Training Demand, Internal Training Need và các tín hiệu liên quan |
| D03-02 | Ưu tiên thương mại | External Training Demand có giá trị trực tiếp cao nhất |
| D03-03 | Provider | Không xem hoạt động bán khóa học là buyer demand |
| D03-04 | Hiring trainer | Tách nhu cầu tuyển dụng trainer khỏi nhu cầu thuê dịch vụ đào tạo |
| D03-05 | Technology adoption | Chỉ là tín hiệu gián tiếp nếu chưa có bằng chứng đào tạo |
| D03-06 | Workshop/Event | Phải xác định đối tượng và mục đích tổ chức |
| D03-07 | Demand Status | Sử dụng 6 trạng thái tại mục 4 |
| D03-08 | Business Role | Sử dụng 5 vai trò tại mục 5 |
| D03-09 | Qualification | Sử dụng 4 nhóm tại mục 6 |
| D03-10 | Evidence | Bắt buộc có bằng chứng và URL truy xuất |
| D03-11 | Classification granularity | Phân loại theo từng tín hiệu, không chỉ theo doanh nghiệp |
| D03-12 | Uncertain cases | Không ép phân loại thành nhu cầu trực tiếp khi thiếu bằng chứng |

Các quyết định này chỉ được thay đổi khi có lý do nghiệp vụ rõ ràng và được Tuyển xác nhận. Team có thể đề xuất điều chỉnh trong quá trình review.

# 14. TEAM CHECKLIST – HOÀN THIỆN TÀI LIỆU T03

## 14.1. Hướng dẫn sử dụng

**Đây là checklist để cả team cùng hoàn thiện chính tài liệu T03 này.**

- Mọi người trực tiếp review và enrich nội dung trong file T03 gốc.
- Không tạo tài liệu mới, không tạo bản T03 riêng và không đổi tên file.
- Khi hoàn thành một công việc, tick `[x]` vào checkbox tương ứng.
- Nếu có nội dung cần chỉnh sửa, bổ sung trực tiếp vào mục liên quan.
- Nếu có vấn đề chưa thống nhất, đánh dấu `[!]` và ghi chú lý do.
- Không tự ý thay đổi các quyết định nghiệp vụ đã được Tuyển xác lập tại mục 13.
- Nếu đề xuất thay đổi định nghĩa nghiệp vụ, phải ghi rõ lý do, ví dụ và ảnh hưởng đến các phần khác.
- Không tick hoàn thành nếu mới chỉ đọc mà chưa thực hiện phần việc được giao.

Quy ước:

- `[ ]` Chưa thực hiện.
- `[x]` Đã hoàn thành.
- `[!]` Đang vướng mắc hoặc cần thống nhất.

## 14.2. Hải – AI Detection & Data Quality

- [x] Review khả năng chuyển Demand Intent thành nhãn phân loại kỹ thuật.
- [x] Review cách biểu diễn Demand Status, Business Role và Qualification.
- [x] Đánh giá các Positive/Negative/Ambiguous Examples.
- [x] Tìm các trường hợp dễ gây nhầm lẫn giữa các Intent.
- [x] Kiểm tra yêu cầu Evidence có thể thực hiện được không.
- [x] Đề xuất các trường hợp cần trả về uncertain/unknown.
- [x] Đề xuất cấu trúc đầu ra phục vụ Classification Module.
- [x] Kiểm tra khả năng áp dụng Hybrid Rule-based + AI.
- [x] Ghi nhận các vấn đề nghiệp vụ cần Tuyển xác nhận.
- [x] Bổ sung đề xuất trực tiếp vào T03.

**Phạm vi review:** Đã bổ sung logic phân loại, các trường hợp dễ nhầm, khả năng kiểm chứng evidence và mapping sang contract T02. Checklist này ghi nhận review thiết kế; chưa xác nhận classifier đã triển khai hoặc tập đánh giá thực tế đã hoàn thành.

**Các điểm `[!]` Hải ghi nhận trong T03 và đang chờ Tuyển chốt:**

1. `[x]` **(Mục 4)** Ưu tiên `confirmed` với `planned`/`ongoing`/`completed` khi một nội dung thỏa nhiều trạng thái.
2. `[x]` **(Mục 6)** Qualification cho tuyển trainer nội bộ và workshop chưa rõ audience; chưa có quy tắc đủ để tự gán nhãn chuẩn.
3. `[x]` **(Mục 7)** Ví dụ “cùng triển khai chương trình đào tạo” chưa phân biệt buyer với partner.
4. `[x]` **(Mục 9.1)** Ranh giới ví dụ ERP bị loại trừ với `technology_adoption` được giữ làm bối cảnh theo phạm vi T04.

## 14.3. Phước – Crawler & Pipeline Engineering

- [x] Review khả năng thu thập các loại nội dung được đề cập trong T03.
- [x] Đánh giá khả năng trích xuất Evidence nguyên văn.
- [x] Kiểm tra khả năng lấy Published Date và Page Title.
- [x] Review các trường hợp nội dung thiếu ngữ cảnh.
- [x] Đề xuất cách xử lý trang có nhiều nội dung đào tạo khác nhau.
- [x] Kiểm tra khả năng duy trì liên kết giữa tín hiệu và trang nguồn.
- [x] Ghi nhận những giới hạn của Crawler ảnh hưởng đến phân loại.
- [x] Bổ sung đề xuất trực tiếp vào T03.

**Các điểm `[!]` Phước ghi nhận trong T03 (Mục 10.1) đang chờ team chốt trước khi sign-off:**
1. `[x]` **(Tuyển & Hải)** Quy ước độ dài `evidence_text` (1–3 câu hoặc 1 đoạn văn kèm `section_heading`). 
2. `[x]` **(Hải)** Xác nhận dùng `section_heading`, `paragraphs`, `clean_text` và `chunks` có offsets theo T02; heading hiện chỉ hỗ trợ ngữ cảnh.

## 14.4. Dũng – Discovery & Data Infrastructure

- [ ] Review các trường dữ liệu nghiệp vụ cần lưu.
- [ ] Đánh giá khả năng lưu Intent, Status, Business Role và Qualification.
- [ ] Kiểm tra khả năng lưu Evidence và Source URL.
- [ ] Review yêu cầu truy xuất nguồn gốc tín hiệu.
- [ ] Đề xuất các trường dữ liệu còn thiếu.
- [ ] Đánh giá khả năng một doanh nghiệp có nhiều tín hiệu khác nhau.
- [ ] Ghi nhận các giới hạn về dữ liệu và lưu trữ.
- [ ] Bổ sung đề xuất trực tiếp vào T03.

## 14.5. Tuyển – Product/Business Owner (PIC)

- [x] Xây dựng định nghĩa Business Training Demand.
- [x] Xác định phạm vi nhu cầu cần phát hiện.
- [x] Định nghĩa Demand Intent.
- [x] Định nghĩa Demand Status.
- [x] Định nghĩa Business Role.
- [x] Xây dựng Demand Qualification.
- [x] Xây dựng Positive Examples.
- [x] Xây dựng Negative Examples.
- [x] Xây dựng Ambiguous Cases.
- [x] Xây dựng Evidence Requirements.
- [x] Xây dựng Business Decision Rules.
- [x] Xác định các quyết định nghiệp vụ baseline tại mục 13.
- [ ] Review các đề xuất từ Dũng, Phước và Hải.
- [ ] Giải quyết các vấn đề nghiệp vụ còn mở.
- [ ] Chốt Business Acceptance sau khi team review.

## 14.6. Điều kiện hoàn thành T03

- [x] Có định nghĩa Business Training Demand.
- [x] Có bộ Intent đề xuất.
- [x] Có Demand Status.
- [x] Có Business Role.
- [x] Có Demand Qualification.
- [x] Có ví dụ tích cực, tiêu cực và trường hợp chưa rõ.
- [x] Có Business Decision Rules.
- [x] Có Evidence Requirements.
- [x] Hải xác nhận khả năng chuyển taxonomy thành Classification Logic; các ca chồng lấn và quy tắc nghiệp vụ chưa đủ rõ đã ghi `[!]` chờ Tuyển chốt, chưa nghiệm thu logic production.
- [ ] Dũng xác nhận khả năng lưu trữ dữ liệu cần thiết.
- [ ] Phước xác nhận khả năng thu thập bằng chứng từ website.
- [ ] Tuyển xử lý các góp ý và xác nhận Business Acceptance.
- [ ] Cả 4 thành viên hoàn thành review.

**Lưu ý:** Những checkbox đã tick ở phần Tuyển thể hiện phần soạn thảo nghiệp vụ V1 đã hoàn thành, không có nghĩa toàn bộ T03 đã được team nghiệm thu.

Hoàn thành T03 không có nghĩa là đã triển khai xong AI Classifier. Đây là mốc thống nhất định nghĩa nghiệp vụ để các bước kỹ thuật tiếp theo có cơ sở thực hiện.

## 14.7. TEAM SIGN-OFF

| Thành viên | Vai trò | Xác nhận |
|---|---|---|
| Dũng | Discovery & Data Infrastructure | [ ] |
| Phước | Crawler & Pipeline Engineering | [ ] |
| Hải | AI Detection & Data Quality | [ ] |
| Tuyển | Product/Business Owner – PIC | [ ] |

---

# CHANGE LOG

| Version | Date | Changes | Author |
|---|---|---|---|
| V1.0 | 15/12/2026 | Initial Business Demand Taxonomy and Business Owner baseline | Tuyển |
| V1.0 | 16/12/2026 | Hải review logic Intent/Status/Role/Qualification, Evidence, mapping T02 và các điểm cần PIC xác nhận | Hải |

**Document status:** Business Owner Draft Completed – Pending Team Review
