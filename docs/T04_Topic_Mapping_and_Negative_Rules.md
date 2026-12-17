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

### 2.3. Khả năng nhận diện và indicators đề xuất (Hải)

Giữ nguyên TOP01–TOP07 và mức ưu tiên tại mục 2.1–2.2. Các từ/cụm từ dưới đây dùng để tìm ứng viên; classifier vẫn phải đối chiếu ngữ cảnh hoạt động, đối tượng học và evidence. Có topic không đồng nghĩa có nhu cầu mua đào tạo.

| Topic | Keyword/semantic indicators tiếng Việt và tiếng Anh | Điều kiện phân biệt |
|---|---|---|
| TOP01 | Phân tích dữ liệu, khoa học dữ liệu, thống kê, dự báo; data analytics, data science, machine learning | Xác định kỹ năng/phương pháp được đào tạo; không gán chỉ vì ngành doanh nghiệp có dữ liệu |
| TOP02 | SQL, Python, truy vấn dữ liệu, lập trình Python, pandas; SQL querying, Python programming, data manipulation | SQL và Python cùng một chương trình vẫn là một mã TOP02; không tự thêm TOP06 vì có database |
| TOP03 | Power BI, Tableau, DAX, báo cáo, trực quan hóa; business intelligence, visualization, reporting, dashboard | Dashboard là sản phẩm phần mềm hoặc nội dung website chưa chứng minh đào tạo BI |
| TOP04 | AI, trí tuệ nhân tạo, GenAI, LLM, prompt, RAG, AI agents | Kiểm tra nội dung nói về năng lực AI của con người, hoạt động công nghệ hay quảng bá; ba bối cảnh không có cùng qualification |
| TOP05 | Power Automate, Power Apps, workflow, tự động hóa quy trình, low-code/no-code | Tự động hóa bằng công cụ/quy trình phù hợp phạm vi; không gán chỉ từ từ “tự động” |
| TOP06 | ETL/ELT, pipeline dữ liệu, kho dữ liệu, data warehouse/lake, Spark, data engineering | Tập trung xây dựng/vận hành hạ tầng và luồng dữ liệu; không đồng nhất mọi khóa SQL với Data Engineering |
| TOP07 | Nội dung đào tạo Data/AI/technology có chủ đề xác định nhưng chưa thuộc TOP01–TOP06 | Phải nêu rõ chủ đề trong evidence và reason; không dùng làm nhãn mặc định cho nội dung thiếu thông tin |

- **Chuẩn hóa để tìm ứng viên:** Có thể tìm không phân biệt hoa/thường hoặc có/không dấu; giữ `clean_text` gốc đã chuẩn hóa để kiểm chứng quote và offsets. Không đối chiếu evidence bằng văn bản đã bỏ dấu/thay từ.
- **Từ viết tắt:** AI, BI, ML, RAG hoặc các tên công cụ đứng một mình chưa đủ; cần câu/đoạn cho biết nghĩa và hoạt động. Từ khóa ở menu/footer hoặc danh sách khóa học liên quan không được gán cho một tín hiệu ở đoạn khác.
- **Giới hạn:** Indicators là baseline để kiểm thử Rules/AI, chưa phải kết quả đo chất lượng; danh sách không có nghĩa mỗi từ khóa tự tạo ra một signal.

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

### 3.4. Biểu diễn multi-topic và xử lý chồng lấn (Hải)

- **Output thống nhất T02:** `topics` là mảng mã TOP01–TOP07 không trùng. Nội dung chưa đủ căn cứ thì `topics=[]` và ghi lý do cần review; không đưa chuỗi `unknown` vào mảng mã topic. `unknown` trong T03 áp dụng cho chiều có hỗ trợ giá trị đó, không phải một Topic ID mới.
- **Evidence theo hoạt động:** Mỗi topic phải được hỗ trợ bởi evidence của chính tín hiệu. Ví dụ một đoạn đào tạo SQL/Power BI và một đoạn khác triển khai AI không cho phép ghép TOP04 vào tín hiệu đào tạo đầu tiên.
- **Không suy diễn quan hệ cha/con:** Power BI không tự kéo theo TOP01, Python không tự kéo theo TOP04, SQL không tự kéo theo TOP06. Gán thêm mã khi nội dung thể hiện một phần kỹ năng/phương pháp tương ứng; không dựa vào việc các công cụ thường được dùng cùng nhau.
- **Không tạo trùng:** SQL và Python cùng hoạt động trả TOP02 một lần; Python/SQL/Power BI cùng chương trình có thể trả TOP02 và TOP03 trên một tín hiệu. Các hoạt động khác nhau cùng trang được tách theo T03 và giữ evidence riêng.
- **Topic chính/phụ:** Contract T02 hiện dùng một mảng, chưa có trường primary/secondary. Thứ tự mảng không có nghĩa ưu tiên thương mại và không dùng để cộng điểm; nếu cần lưu riêng topic chính/phụ, Hải và Dũng thống nhất contract trước khi thêm trường.
- `[x]` **Tuyển – ranh giới TOP01/TOP04 và TOP02/TOP06:** ML thuộc TOP01 trong bảng hiện hành nhưng có thể xuất hiện trong chương trình AI; SQL có thể là một phần khóa Data Engineering. Đề xuất giữ mã theo nội dung kỹ năng thể hiện cụ thể, không tự gắn mã nhóm rộng hơn chỉ vì cùng công nghệ. Cần Tuyển chốt các ca có nội dung chồng lấn trước khi dùng làm nhãn chuẩn H02.
1. ML là một nhánh của AI, không tạo hai topic riêng chỉ vì bài viết đồng thời nhắc đến AI và Machine Learning.
2. SQL thuộc nhóm Data Analytics/Data Engineering tùy mục đích sử dụng.
3. Data Pipeline, ETL/ELT, Data Warehouse, Data Lake thuộc Data Engineering.
4. Nếu bài viết thực sự có nhiều nhu cầu đào tạo độc lập thì cho phép gắn nhiều topic.
- `[x]` **Tuyển – ranh giới TOP07:** Đề xuất chỉ dùng TOP07 khi chủ đề đào tạo liên quan được nêu rõ và chưa khớp TOP01–TOP06; cần xác nhận ví dụ bao gồm/loại trừ ở ranh giới “technology” để classifier không tự mở rộng phạm vi. Nội dung không rõ chủ đề vẫn giữ review theo T02, không mặc định TOP07.
 1. Chỉ gắn TOP07 khi nội dung liên quan trực tiếp đến công nghệ, kỹ năng hoặc hoạt động Data/AI nhưng chưa thuộc rõ TOP01–TOP06.
2. Không gắn TOP07 cho nội dung chuyển đổi số chung chung, ERP/CRM đơn thuần hoặc tin tức công nghệ không liên quan đào tạo.
3. Nếu nội dung thuộc TOP01–TOP06 thì ưu tiên topic chuyên biệt, không gắn thêm TOP07 chỉ để dự phòng.
4. Nếu không xác định được topic phù hợp thì để unknown, không ép phân loại TOP07.

5. Không gắn topic chỉ vì từ khóa xuất hiện thoáng qua; phải có ngữ cảnh thể hiện nhu cầu hoặc hoạt động liên quan.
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

### 5.8. Áp dụng Negative Rules trong classifier (Hải)

- **Đánh giá theo từng hoạt động:** Tách chủ thể, hành động, đối tượng học và vai trò trước khi áp dụng loại trừ. Không loại toàn bộ company/page chỉ vì một đoạn là quảng cáo khóa học, URL là `/careers` hoặc industry là Education.
- **Tách topic khỏi qualification:** Nội dung bán khóa Python có thể xác định TOP02 nhưng vẫn là provider/excluded; nhắc đúng topic không vượt qua Negative Rules. Doanh nghiệp triển khai AI có thể là `technology_adoption`/`contextual_signal` theo T03, không trở thành `direct_demand`.
- **Tuyển dụng:** Yêu cầu SQL/Python trong mô tả việc làm không phải nhu cầu đào tạo. Kiểm tra nhiệm vụ thực tế khi gặp “AI Trainer”; gán nhãn/huấn luyện mô hình không mặc định là giảng dạy cho nhân viên. Nếu có hoạt động đào tạo riêng trong cùng bài thì đánh giá hoạt động đó độc lập.
- **Ngữ cảnh và phủ định:** Phân biệt “tìm đơn vị đào tạo” với “không tìm đơn vị đào tạo”, nội dung trích lời khách hàng, thông báo của đối tác hoặc bài viết thuật lại sự kiện cũ. Không chuyển nhu cầu của bên được nhắc tới thành nhu cầu của doanh nghiệp phát hành trang.
- **Reason và review:** Ghi reason chỉ rõ mục 5.1–5.7 được áp dụng và evidence của ứng viên. Phân biệt loại trừ có căn cứ, trùng lặp, nguồn chưa xác minh và lỗi xử lý; không dùng cùng một kết quả `not_training_demand` cho mọi trường hợp. Output review/errors theo T02, không tự thêm enum nghiệp vụ.
- **Thiếu dữ liệu:** Trang chỉ có ảnh/PDF chưa đọc, trang JavaScript bị bỏ qua, chunk lỗi hoặc nội dung bị cắt là thiếu phạm vi xử lý. Không biến các trường hợp này thành negative examples của nội dung đã đọc đầy đủ.
- `[x]` **Tuyển – thống nhất mục 5.1/5.5 với 5.2:** Mục 5.1 có ví dụ doanh nghiệp đang ứng dụng AI, mục 5.5 có tin đầu tư hạ tầng và chỉ giữ khi có evidence đào tạo; mục 5.2/T03 lại cho phép ghi nhận technology adoption là tín hiệu bối cảnh. Đề xuất phân biệt “không đủ điều kiện buyer demand” với “loại khỏi mọi tín hiệu”, giữ bối cảnh đúng chủ thể khi phù hợp phạm vi. Chờ Tuyển chốt, chưa tự sửa các ví dụ hoặc gán nhãn chuẩn cho ca mâu thuẫn.
1. Technology Adoption đơn thuần không phải buyer demand.
2. Vẫn lưu contextual_signal nếu có liên quan trực tiếp đến Data/AI.
3. Không cho signal này vào nhóm direct_demand.
4. Nếu có bằng chứng đào tạo nhân sự liên quan thì phân loại lại theo intent và qualification tương ứng.
5. ERP/CRM hoặc chuyển đổi số chung chung vẫn excluded.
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

### 6.1. Ca kiểm tra topic và false positive đề xuất (Hải)

Các câu dưới đây là ví dụ synthetic để kiểm tra rule/prompt; tập đánh giá thực tế H02 cần URL, snapshot và nhãn người review xác nhận.

| Nội dung minh họa | Topic/hướng xử lý | False positive cần tránh |
|---|---|---|
| “Đào tạo SQL, Python và Power BI cho phòng phân tích.” | Một hoạt động, TOP02 và TOP03 | Lặp TOP02, tự thêm AI hoặc tạo nhiều lead |
| “Tìm đối tác đào tạo GenAI cho nhân viên.” | TOP04, phân loại nhu cầu theo T03 | Suy diễn thêm TOP01 chỉ vì AI có dùng dữ liệu |
| “Trung tâm tuyển sinh khóa Python.” | Có căn cứ TOP02 nhưng provider/excluded | Biến chủ đề đúng thành nhu cầu mua |
| “Tuyển Python Developer, yêu cầu SQL.” | Tin tuyển dụng thông thường, không chứng minh đào tạo | Suy ra công ty cần mua khóa TOP02 |
| “Công ty tổ chức đào tạo”, không có nội dung chuyên môn | `topics=[]`, review chủ đề | Gán TOP07 vì không tìm được keyword |
| “Tìm đơn vị đào tạo Data Pipeline và ETL.” | TOP06 khi nội dung hỗ trợ đúng nghĩa dữ liệu | Mọi từ “pipeline” đều thành Data Engineering |
| Trang có menu “AI”, bài chính chỉ giới thiệu doanh nghiệp | Không lấy menu làm evidence của tín hiệu | Gán TOP04 từ boilerplate |
| “Không có kế hoạch thuê đào tạo AI trong năm nay.” | Nhận ra topic nhưng không xác nhận direct demand | Bỏ từ phủ định khi trích quote |
| Đào tạo ML trong một chương trình AI rộng hơn | Giữ evidence và review ranh giới TOP01/TOP04 nếu chưa chốt | Mặc định gán cả hai theo quan hệ khái niệm |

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
  - Nội dung chi tiết chương trình đào tạo nằm trong ảnh poster, slide nhúng, bảng phức tạp hoặc file PDF đính kèm chưa trích xuất được trong MVP, có thể làm thiếu thông tin để gán topic cụ thể. **Phản hồi Hải:** Giữ `topics=[]` và lý do cần review nếu chưa đủ evidence; chỉ dùng TOP07 khi đọc được chủ đề liên quan rõ ràng nhưng chưa thuộc TOP01–TOP06.
  - Website SPA render hoàn toàn bằng JavaScript bị bỏ qua ở MVP (`js_rendered_skipped`).
  - Các trang quá ngắn (`low_context`) hoặc chỉ có từ viết tắt thiếu ngữ cảnh dễ gây nhầm lẫn topic. **Phản hồi Hải:** Biểu diễn topic chưa rõ bằng `topics=[]` và lý do cần review theo contract T02; chỉ dùng `unknown` cho chiều nhãn có giá trị này theo T03.

**Điểm `[!]` cần team xác nhận trong T04:**
- `[x]` **(Hải):** Xác nhận dùng `page_type` hiện có trong `ProcessedPage` (`careers`, `news`, `training`, `products`, `about`, `other`) để hỗ trợ ngữ cảnh. Không cần thêm field mới; loại trừ dựa trên nội dung/evidence, không chỉ dựa URL hoặc page_type.

### 7.2. Đánh giá Topic Mapping và Negative Rules (Hải)

- **Dữ liệu:** Tập H02 gồm positive, negative và ambiguous tiếng Việt/Anh; có mẫu cho TOP01–TOP07, multi-topic, từ viết tắt, phủ định, provider, tuyển dụng và technology adoption. Lưu URL chính thức, snapshot/hash, evidence và lý do gán nhãn; tách ví dụ synthetic với mẫu website thực tế.
- **Nhãn chuẩn:** Review độc lập tập topic của từng hoạt động và qualification theo T03. Các ranh giới chưa được Tuyển chốt giữ trong nhóm ambiguous, không ép nhãn hoặc tính là ground truth cho điểm tổng. Báo cáo riêng số lượng mẫu bị loại khỏi phép tính vì chưa thống nhất.
- **Chỉ số:** Đo precision/recall/F1 theo từng topic, micro/macro F1 và tỷ lệ tập topic khớp hoàn toàn cho multi-topic. Báo cáo cỡ mẫu từng mã và các cặp bị nhầm; không dùng accuracy tổng làm chỉ số duy nhất khi nhiều negative examples.
- **Negative Rules:** Đếm provider/recruitment/keyword-only bị đưa nhầm thành buyer demand và buyer demand bị lọc mất. Kiểm tra false negative của bước Rules trên cả mẫu đã bị lọc, thay vì chỉ đo các trang được gửi AI.
- **Quy trình:** So sánh baseline Rules với Hybrid trên cùng tập độc lập; các chunk cùng trang/sự kiện không nằm ở hai tập phát triển/đánh giá. Ghi phiên bản taxonomy/topic rules/prompt/model/chunk policy để tái lập; thay rule/topic mapping ảnh hưởng kết quả phải đổi `detection_version` theo T02.
- `[!]` **Hải & Tuyển:** Chưa có báo cáo đo topic mapping thực tế trong lượt review này. Hải tiếp tục H02/H06; Tuyển chốt tiêu chí chấp nhận, cách giải quyết bất đồng nhãn và threshold sau khi có dữ liệu. Không tick classifier đạt chất lượng production dựa trên các ví dụ ở mục 6.1.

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

- [x] Review khả năng phân loại TOP01–TOP07.
- [x] Kiểm tra topic có bị trùng lặp hoặc chồng lấn không.
- [x] Đề xuất keyword/semantic indicators cho từng topic.
- [x] Review negative rules và các trường hợp false positive.
- [x] Xác định cách classifier xử lý multi-topic.
- [x] Đề xuất phương pháp đánh giá topic mapping.
- [x] Bổ sung trực tiếp vào T04 gốc.

**Phạm vi review:** Đã bổ sung indicators, multi-topic, Negative Rules, các ca dễ nhầm và phương pháp đánh giá; chưa xác nhận classifier đã triển khai hoặc đạt chất lượng thực tế.

**Các điểm `[!]` Hải ghi nhận trong T04:**

1. `[x]` **(Mục 3.4 – Tuyển)** Chốt ranh giới các topic chồng lấn và cách gán mã cho ML/AI, SQL/Data Engineering.
2. `[x]` **(Mục 3.4 – Tuyển)** Chốt ví dụ bao gồm/loại trừ cho TOP07 ở ranh giới chủ đề công nghệ liên quan.
3. `[x]` **(Mục 5.8 – Tuyển)** Phân biệt loại khỏi buyer demand với loại mọi tín hiệu bối cảnh ở technology adoption.
4. `[!]` **(Mục 7.2 – Hải & Tuyển)** Hoàn thiện tập mẫu, đo chất lượng và chốt tiêu chí nghiệm thu sau thử nghiệm.

### 10.3. Phước – Crawler & Pipeline Engineering Owner

- [x] Kiểm tra crawler có thu thập được các loại trang chứa tín hiệu đào tạo không.
- [x] Review khả năng trích xuất nội dung và ngữ cảnh.
- [x] Kiểm tra khả năng giữ lại evidence và source URL.
- [x] Đánh giá trường hợp một trang có nhiều tín hiệu/topic.
- [x] Đề xuất các giới hạn kỹ thuật ảnh hưởng đến topic mapping.
- [x] Bổ sung trực tiếp vào T04 gốc.

**Điểm `[!]` Phước ghi nhận trong T04 (Mục 7.1) đang chờ chốt:**
1. `[x]` **(Hải)** Xác nhận dùng `page_type` hiện có làm ngữ cảnh; không loại trừ chỉ từ URL hoặc loại trang.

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
- [x] Hải xác nhận tính khả thi ở mức thiết kế; ranh giới topic/negative rules chưa thống nhất đã ghi `[!]`, chưa xác nhận chất lượng production.
- [ ] Phước xác nhận khả năng thu thập evidence.
- [ ] Dũng xác nhận khả năng lưu trữ và truy vấn.
- [ ] Tuyển xác nhận business acceptance.
- [ ] Cả 4 thành viên sign-off.

**Lưu ý:** Hoàn thành T04 nghĩa là thống nhất được taxonomy chủ đề và quy tắc nghiệp vụ, không có nghĩa là classifier đã được code hoặc đạt chất lượng production.

## 11. Change Log

| Version | Date | Description | Owner |
|---|---|---|---|
| V1.0 | 15/12/2026 | Initial Business Owner Draft | Tuyển |
| V1.0 | 16/12/2026 | Hải review indicators, multi-topic, Negative Rules, phương pháp đánh giá và xác nhận page_type | Hải |

**Current Status:** Business Owner Draft Completed – Pending Team Review
