# SELLBIRD – B2B TRAINING DEMAND RADAR
# T02 – SYSTEM ARCHITECTURE & DATA FLOW

**Phiên bản:** V1.0  
**Trạng thái:** Tuyển đã hoàn thiện bản nền – Chờ team review và thống nhất  
**Người phụ trách:** Tuyển – Product/Business Owner (PIC)  
**Đối tượng đọc:** Dũng, Phước, Hải và Tuyển

---

# 1. Mục đích của tài liệu

Tài liệu này mô tả cách Sellbird được tổ chức và cách dữ liệu di chuyển từ lúc tìm kiếm doanh nghiệp cho đến khi tạo ra một tín hiệu nhu cầu đào tạo có thể sử dụng được.

Mục tiêu là giúp cả team có cùng một hình dung về hệ thống trước khi triển khai từng module.

T02 tập trung vào ba nội dung:

- **System Architecture:** Hệ thống gồm những thành phần nào và chúng phối hợp với nhau ra sao?
- **Data Flow:** Dữ liệu đi qua những bước nào, từ đầu vào đến đầu ra?
- **Module Responsibility:** Mỗi thành phần chịu trách nhiệm thực hiện công việc gì?

Tài liệu không đi sâu vào cách viết code, cấu hình API hay thiết kế chi tiết database. Những nội dung đó sẽ được cụ thể hóa trong quá trình triển khai và các tài liệu kỹ thuật liên quan.

# 2. Tổng quan kiến trúc Sellbird

Sellbird được thiết kế theo mô hình pipeline xử lý dữ liệu.

Có thể hiểu đơn giản: hệ thống nhận thông tin đầu vào, xử lý lần lượt qua nhiều công đoạn, sau đó lưu lại những kết quả có giá trị.

Pipeline tổng thể gồm 7 thành phần:

1. **Company Discovery:** Tìm kiếm doanh nghiệp.
2. **Website Verification:** Kiểm tra website chính thức.
3. **Website Crawler:** Thu thập nội dung công khai từ website.
4. **Content Processing:** Làm sạch, chuẩn hóa và loại bỏ dữ liệu không cần thiết.
5. **Demand Detection:** Phát hiện và phân loại tín hiệu nhu cầu đào tạo.
6. **Scoring & Deduplication:** Đánh giá mức độ ưu tiên và loại bỏ dữ liệu trùng lặp.
7. **Data Storage:** Lưu trữ kết quả vào hệ thống.

Ngoài ra, hệ thống cần có một thành phần điều phối để quản lý toàn bộ quá trình chạy, theo dõi trạng thái và xử lý lỗi.

## 2.1. Sơ đồ kiến trúc tổng quan

```text
                 SEARCH PROVIDER
                  (Company Search)
                         |
                         v
                1. COMPANY DISCOVERY
                Tìm kiếm doanh nghiệp
                         |
                         v
                2. WEBSITE VERIFICATION
                Xác minh website chính thức
                         |
                         v
                  3. WEBSITE CRAWLER
                Thu thập nội dung website
                         |
                         v
                 4. CONTENT PROCESSING
               Làm sạch và chuẩn hóa dữ liệu
                         |
                         v
                 5. DEMAND DETECTION
                Phát hiện nhu cầu đào tạo
                    /          \
                   /            \
             RULE ENGINE      AI CLASSIFIER
                   \            /
                    \          /
                         |
                         v
               6. SCORING & DEDUPLICATION
               Đánh giá và loại bỏ trùng lặp
                         |
                         v
                  7. DATA STORAGE
                   SUPABASE
                         |
                         v
                 SELLBIRD DATA OUTPUT
```

**Pipeline Orchestrator** quản lý việc thực hiện các bước trên, từ lúc bắt đầu một lần quét cho đến khi hoàn thành hoặc ghi nhận lỗi.

**GitHub Actions** là môi trường dự kiến để khởi chạy pipeline tự động hoặc thủ công. Đây không phải nơi lưu trữ dữ liệu lâu dài.

## 2.2. Nguyên tắc kiến trúc

Sellbird cần tuân thủ một số nguyên tắc:

**1. Tách biệt từng công đoạn**

Mỗi module đảm nhiệm một nhiệm vụ rõ ràng. Khi cần thay đổi Search Provider, Crawler hoặc AI Provider, không nên phải viết lại toàn bộ hệ thống.

**2. Dữ liệu phải có nguồn gốc**

Mọi tín hiệu nhu cầu đều phải truy ngược được về doanh nghiệp, website, trang nội dung và bằng chứng gốc.

**3. AI không quyết định mọi thứ**

Rules và AI có vai trò bổ trợ. Rules xử lý các điều kiện rõ ràng, AI hỗ trợ hiểu ngữ cảnh phức tạp hơn.

**4. Có thể chạy lại mà không tạo dữ liệu trùng**

Nếu một lần quét bị lỗi giữa chừng, hệ thống cần có khả năng tiếp tục hoặc chạy lại mà không tạo ra các bản ghi trùng lặp.

**5. Tách biệt dữ liệu Sellbird và Radar Leads**

Sellbird sử dụng Supabase project riêng, không sử dụng chung database của MCNA Radar Leads.

**6. Ưu tiên khả năng vận hành với chi phí thấp**

MVP cần tận dụng các thành phần có sẵn và bắt đầu với phương án chi phí thấp. Việc sử dụng dịch vụ trả phí hoặc AI API cần được đánh giá bằng kết quả thử nghiệm và đề xuất ngân sách riêng, không mặc định bật ngay từ đầu.

# 3. Chi tiết từng thành phần

## 3.1. Company Discovery – Tìm kiếm doanh nghiệp

**Mục tiêu:** Tìm ra những doanh nghiệp có khả năng thuộc thị trường mục tiêu của MCNA.

Đây là điểm bắt đầu của hệ thống.

Hệ thống sử dụng Search Provider để tìm kiếm thông tin doanh nghiệp dựa trên các từ khóa, truy vấn và tiêu chí đã xác định.

Ví dụ:

- Doanh nghiệp sản xuất tại Việt Nam.
- Công ty công nghệ tại Hà Nội.
- Ngân hàng và tổ chức tài chính tại Việt Nam.
- Doanh nghiệp bán lẻ có hoạt động chuyển đổi số.

Các truy vấn có thể được thiết kế bằng tiếng Việt và tiếng Anh.

**Đầu vào:**
- Danh sách truy vấn tìm kiếm.
- Thị trường mục tiêu.
- Tiêu chí tìm kiếm doanh nghiệp.
- Search Provider.

**Đầu ra:**
- Tên doanh nghiệp.
- Website/domain được tìm thấy.
- URL nguồn phát hiện.
- Thông tin nhận diện ban đầu nếu có.

**Lưu ý:** Kết quả tìm kiếm ban đầu chỉ là doanh nghiệp ứng viên. Chưa được mặc định website tìm thấy là website chính thức.

**Người phụ trách chính:** Dũng.

### Đề xuất kỹ thuật Company Discovery (Dũng)

- **Search Provider cho MVP:** Đề xuất dùng **Serper Google Search API** (`google.serper.dev/search`, hỗ trợ `gl=vn`, `hl=vi`/`en`) vì chi phí thấp, có gói free credit ban đầu để test và trả JSON gọn dễ parse. Thiết kế theo dạng `SearchProvider` adapter để sau này có thể đổi provider khác mà không sửa pipeline.
- **Quản lý truy vấn:** Lưu danh sách query theo ngành/chủ đề trong `config/queries.yml` (có giới hạn `max_results_per_query` và `max_companies_per_run` để kiểm soát chi phí ngay từ tầng discovery).
- **Tái sử dụng mã nguồn gốc:** Kế thừa cơ chế kiểm soát ngân sách/batch và chuẩn hóa domain từ `upstream/sellbird/collectors/discover.py`, bỏ các phần local-SMB/US-listings không thuộc phạm vi MVP.
- **Đầu ra chuẩn hóa:** Trả về danh sách `CompanyTarget` khớp với `app/contracts.py` (`company_id`, `company_name`, `normalized_domain`, `official_url`, `verification_status`) kèm metadata nguồn phát hiện (`discovery_query`, `source_url`) để lưu vào bảng `companies`.
- `[x]` **Xác nhận với Tuyển:** Đã cấp SERPER API KEY, lưu ở trong repository secret trong github.

## 3.2. Website Verification – Xác minh website

**Mục tiêu:** Xác định website được tìm thấy có thực sự thuộc về doanh nghiệp hay không.

Ví dụ, khi hệ thống tìm thấy doanh nghiệp ABC, kết quả có thể chứa nhiều đường dẫn khác nhau:

- Website chính thức của ABC.
- Trang danh bạ doanh nghiệp.
- Bài viết báo chí nhắc đến ABC.
- Trang tuyển dụng của bên thứ ba.

Sellbird cần ưu tiên website chính thức của doanh nghiệp.

Các bước kiểm tra có thể bao gồm:

- Kiểm tra domain và thông tin nhận diện doanh nghiệp.
- Kiểm tra nội dung giới thiệu và tên thương hiệu.
- Kiểm tra khả năng truy cập website.
- Phân biệt website chính thức với website bên thứ ba.

Nếu chưa đủ cơ sở xác minh, doanh nghiệp cần được đánh dấu chưa xác minh thay vì tự động coi là hợp lệ.

**Đầu vào:**
- Tên doanh nghiệp.
- Domain và URL tìm thấy.
- Thông tin nhận diện ban đầu.

**Đầu ra:**
- Website chính thức đã xác minh.
- Domain chuẩn hóa.
- Trạng thái xác minh.
- Lý do nếu không thể xác minh.

**Người phụ trách chính:** Dũng, phối hợp với Phước.

### Đề xuất kỹ thuật xác minh website (Phước – phối hợp Dũng)

- Tận dụng các helper có sẵn trong `upstream/sellbird/collectors/discover.py`: `normalize_domain`, `is_junk`, `name_matches_domain`, `site_name_from_html`.
- Mở rộng danh sách loại trừ domain bên thứ ba tại Việt Nam (danh bạ doanh nghiệp như `masothue.com`, `hosocongty.vn`, `trangvangvietnam.com`; sàn tuyển dụng `topcv.vn`, `vietnamworks.com`; báo chí; mạng xã hội).
- Kiểm tra khả năng truy cập thực tế qua `public_http_client()` (`upstream/sellbird/public_http.py`) để xác thực URL/redirect an toàn (chống SSRF) và đối chiếu tên thương hiệu trên trang chủ.
- Nếu không đạt ngưỡng xác minh hoặc gặp challenge/lỗi truy cập kéo dài, đánh dấu `unverified` thay vì đưa thẳng vào crawler.

**Xác nhận của Dũng:** Thống nhất dùng chung các helper đã bọc sẵn tại `app/crawling/upstream_adapter.py` (`normalize_domain`, `is_third_party_or_junk_domain`, `name_matches_domain`, `public_http_client`) để tránh trùng lặp code giữa Discovery và Crawler. Quy tắc sinh `company_id`: sinh định danh ổn định (UUID hoặc hash cố định theo `normalized_domain`) để đảm bảo idempotency khi chạy lại.

## 3.3. Website Crawler – Thu thập nội dung website

**Mục tiêu:** Đọc và thu thập những nội dung công khai trên website chính thức có khả năng chứa thông tin về nhu cầu đào tạo.

Sau khi xác minh website, hệ thống sẽ truy cập các trang phù hợp.

Các nhóm trang ưu tiên:

| Nhóm trang | Nội dung có thể tìm thấy |
|---|---|
| About Us | Giới thiệu doanh nghiệp, lĩnh vực hoạt động |
| News / Blog | Tin tức, kế hoạch và hoạt động mới |
| Careers | Tuyển dụng, yêu cầu kỹ năng, phát triển nhân sự |
| Training / Academy | Chương trình đào tạo và nâng cao năng lực |
| Events / Workshop | Hội thảo, sự kiện và hoạt động chuyên môn |
| Partnership | Nhu cầu tìm kiếm đối tác hoặc hợp tác |

Crawler không cần tải toàn bộ website. Hệ thống cần ưu tiên những trang có khả năng cung cấp thông tin hữu ích.

Một số nguyên tắc:

- Chỉ thu thập nội dung công khai trên website chính thức.
- Tôn trọng robots.txt và các giới hạn truy cập phù hợp.
- Có giới hạn số trang và thời gian xử lý mỗi domain.
- Tránh gửi quá nhiều request liên tiếp đến một website.
- Không truy cập các khu vực yêu cầu đăng nhập hoặc vượt qua cơ chế bảo vệ truy cập.

**Đầu vào:**
- Domain đã xác minh.
- Danh sách URL hoặc sitemap.
- Quy tắc thu thập dữ liệu.

**Đầu ra:**
- URL trang đã thu thập.
- Nội dung trang.
- Tiêu đề.
- Thời điểm thu thập.
- Trạng thái xử lý.
- Thông tin lỗi nếu có.

**Người phụ trách chính:** Phước.

### Đánh giá tái sử dụng mã nguồn Sellbird hiện có (Phước)

| Module trong `upstream/sellbird/` | Mức độ tái sử dụng | Ghi chú kỹ thuật |
|---|---|---|
| `public_http.py` | **Tái sử dụng trực tiếp** | `PublicHTTPTransport` & `public_http_client()` đã có sẵn cơ chế chống SSRF cho request và redirect (chặn private/loopback/link-local/metadata IP). |
| `collectors/discover.py` | **Tái sử dụng chọn lọc** | Lấy các hàm chuẩn hóa và xác minh domain (`normalize_domain`, `is_junk`, `name_matches_domain`, `site_name_from_html`). |
| `collectors/profile.py` | **Tái sử dụng chọn lọc (helper)** | Tận dụng `_resolve_site`, `looks_like_challenge`, `_strip_code`, `_text`, `_page_title`, `_page_date`, `fold_accents`, `nfc`. **Không** dùng nguyên khối `ProfileCollector` vì code gốc phục vụ startup Mỹ, phụ thuộc `state` SQLite cũ và có `detect_people` (vi phạm phạm vi T01). |
| `collectors/ats.py`, `startups.py`, `recommended.py` | **Không sử dụng cho MVP** | Thuộc logic ATS/funding/affiliate không nằm trong phạm vi Sellbird B2B Training Radar. |

**Các phần cần viết mới cho Crawler:** kiểm tra `robots.txt`, phân tích `sitemap.xml`, crawler cùng domain có giới hạn, bộ ưu tiên URL tiếng Việt/Anh, rate limit theo từng domain và trích xuất sạch nội dung chính.

### Chiến lược tìm và ưu tiên trang đào tạo (Phước)

1. Kiểm tra `robots.txt` trước khi gửi request tới domain; tuân thủ `Disallow` và `Crawl-delay`.
2. Khám phá URL theo thứ tự: `sitemap.xml` (nếu có) → trang chủ và các liên kết nội bộ cùng domain (độ sâu tối đa `max_depth = 2`).
3. Chấm điểm ưu tiên URL và anchor text theo nhóm từ khóa tiếng Việt & tiếng Anh:
   - Đào tạo / Học viện: `/dao-tao`, `/hoc-vien`, `/training`, `/academy`, `/learning`, `/upskilling`.
   - Tin tức / Sự kiện: `/tin-tuc`, `/news`, `/blog`, `/su-kien`, `/events`, `/workshop`, `/seminar`.
   - Hợp tác / Mua sắm / Mời thầu: `/hop-tac`, `/partnership`, `/thong-bao`, `/moi-thau`, `/tender`, `/rfp`.
   - Tuyển dụng / Giới thiệu: `/tuyen-dung`, `/careers`, `/gioi-thieu`, `/about`.
4. Bỏ qua các URL không chứa giá trị nội dung (đăng nhập, giỏ hàng, tìm kiếm nội bộ, trang phân trang sâu, file media/ảnh/video).

### Giới hạn crawl đề xuất cho MVP (Phước)

- `MAX_PAGES_PER_DOMAIN`: **15–20 trang/domain** (ưu tiên các URL có điểm liên quan cao nhất).
- `REQUEST_TIMEOUT_SECONDS`: **12–15 giây/request**.
- `CRAWL_DELAY_SECONDS`: **1.0–2.0 giây/request** trên cùng domain (lấy giá trị lớn hơn nếu `robots.txt` yêu cầu `Crawl-delay` cao hơn).
- Giới hạn dung lượng phản hồi: tối đa **2 MB/trang**; chỉ xử lý trang HTML công khai, bỏ qua và ghi nhận khi gặp login wall/CAPTCHA/bot challenge (`looks_like_challenge`).
- Định danh crawler: gửi `User-Agent` rõ ràng, minh bạch cho các request thu thập công khai theo quy định an toàn trong `README.md`.

**Điểm kỹ thuật cần team thống nhất:**
- `[x]` **Website SPA / render hoàn toàn bằng JavaScript (React/Next/Vue):** Đề xuất MVP chỉ dùng HTTP tĩnh (`httpx`) để tối ưu chi phí và thời gian chạy trên GitHub Actions, đồng thời gắn trạng thái `js_rendered_skipped` để đo tỷ lệ hụt dữ liệu ở giai đoạn chạy thử (GĐ 7) trước khi cân nhắc headless browser. Nhờ Tuyển và team xác nhận. **Tuyển xác nhận**
- `[x]` **Tài liệu PDF/DOCX đính kèm (ví dụ thông báo mời thầu/RFP):** Đề xuất MVP chỉ xử lý trang HTML và lưu lại URL tài liệu đính kèm nếu phát hiện, chưa parse nội dung PDF trong MVP. Nhờ Tuyển và Hải xác nhận. **Tuyển xác nhận**

## 3.4. Content Processing – Làm sạch và chuẩn hóa dữ liệu

**Mục tiêu:** Chuyển nội dung website thành dữ liệu dễ xử lý và phân tích.

Nội dung thu thập từ website thường chứa nhiều thành phần không cần thiết:

- Menu điều hướng.
- Footer.
- Banner quảng cáo.
- Nội dung lặp lại.
- HTML và mã định dạng.
- Thông tin không liên quan đến nhu cầu đào tạo.

Do đó, hệ thống cần xử lý trước khi đưa nội dung vào bước nhận diện nhu cầu.

Các công việc chính:

1. Trích xuất nội dung văn bản.
2. Loại bỏ HTML và các thành phần không cần thiết.
3. Chuẩn hóa khoảng trắng, ký tự và định dạng.
4. Nhận diện ngôn ngữ.
5. Loại bỏ nội dung trùng lặp.
6. Lưu lại URL và thông tin nguồn gốc.

Ví dụ:

Nội dung ban đầu:

```html
<html>
  <body>
    <nav>Home | About | Contact</nav>
    <h1>AI Training Program</h1>
    <p>We are looking for a partner
       to train our employees in AI.</p>
    <footer>Copyright 2026</footer>
  </body>
</html>
```

Sau khi xử lý:

```text
Title: AI Training Program

Content:
We are looking for a partner to train
our employees in AI.
```

**Đầu vào:** Nội dung trang web đã thu thập.

**Đầu ra:** Văn bản sạch, chuẩn hóa và có thể truy xuất về URL gốc.

**Người phụ trách chính:** Phước.

### Quy tắc làm sạch và trích xuất metadata (Phước)

- Trích xuất nội dung chính (main content) bằng parser chuyên dụng (ưu tiên `trafilatura`, fallback `BeautifulSoup` loại bỏ `<nav>`, `<footer>`, `<header>`, `<aside>`, `<script>`, `<style>`, banner/popup).
- Chuẩn hóa văn bản về Unicode **NFC**, chuẩn hóa khoảng trắng nhưng giữ cấu trúc đoạn văn để bảo toàn ngữ cảnh cho bước trích xuất `evidence_text`.
- Nhận diện ngôn ngữ nội dung (`vi`, `en`, hoặc `mixed`).
- Trích xuất ngày đăng gốc (`published_at`) theo thứ tự ưu tiên: JSON-LD (`datePublished`) → thẻ `<meta>` (`article:published_time`, `pubdate`) → thẻ `<time>` → mẫu ngày trong URL/nội dung (`_page_date`). **Không** lấy `fetched_at` hoặc ngày cập nhật (`og:updated_time`) thay cho `published_at`; nếu không xác định được thì để `null`.
- Tính `canonical_url` và `content_hash` (SHA-256 trên `clean_text` đã chuẩn hóa) để phục vụ chống trùng lặp và tránh chạy lại classifier khi nội dung trang không đổi.

### Data Contract đầu vào / đầu ra giữa các bước xử lý (Phước – cần Dũng & Hải xác nhận)

| Chuyển giao | Các trường dữ liệu đề xuất |
|---|---|
| `Verification → Crawler` | `company_id`, `company_name`, `normalized_domain`, `official_url`, `verification_status` |
| `Crawler → Content Processing` | `company_id`, `url`, `canonical_url`, `http_status`, `raw_html`, `fetched_at`, `crawl_status`, `crawl_error` |
| `Content Processing → Demand Detection` | `page_id`, `company_id`, `canonical_url`, `page_title`, `clean_text`, `paragraphs`, `chunks` (kèm offsets), `truncated`, `unprocessed_char_count`, `language`, `published_at`, `fetched_at`, `content_hash` |

- **Đầu vào Demand Detection (Hải):** Giữ `ProcessedPage` tại `app/contracts.py`; nhận `clean_text`, `paragraphs` và `chunks` do Content Processing cung cấp. Dùng `clean_text` làm văn bản chuẩn để đối chiếu evidence và `ContentChunk.char_start`/`char_end` để truy về vị trí nguồn. Classifier không chia lại các chunk đã nhận hoặc làm thay đổi văn bản nguồn.
- **Metadata hỗ trợ (Hải):** Giữ các trường hiện có `section_heading`, `page_type`, `low_context`, `discovered_attachments` bên cạnh các trường trong bảng trên. `page_type` suy từ URL chỉ là gợi ý ngữ cảnh, không phải điều kiện loại trừ; `low_context` yêu cầu kiểm tra thêm thay vì tự động kết luận không có nhu cầu. `section_heading` hiện chỉ là một tiêu đề của trang, chưa phải cấu trúc phân cấp cho từng đoạn.
- `[x]` **Phước & Hải – giới hạn đầu vào chạy thử:** Hải xác nhận dùng cấu hình hiện có `max_chunk_chars=4000`, `max_chunks_per_page=10` làm baseline thử nghiệm; ghi nhận `truncated` và `unprocessed_char_count`, không coi phần chưa đọc là kết quả âm tính. Đây là giới hạn ký tự, chưa phải giới hạn token hoặc ngân sách API.
  - **Cập nhật Phước:** Đã triển khai `ContentChunk` (`chunk_index`, `text`, `char_start`, `char_end`, `section_heading`, `processing_status`), giới hạn cấu hình được, cờ `truncated` + `unprocessed_char_count`, `processing_status="partial_truncated"`, và `AttachmentMeta` (URL + `filename`, `file_ext`, `anchor_text`) trong `app/contracts.py` & `app/extraction/content_processor.py`.
  - **Quy tắc xử lý của Hải:** Kiểm tra `clean_text[char_start:char_end] == chunk.text` với offsets tính theo ký tự Python, đầu bao gồm/cuối không bao gồm. Phân tích từng chunk với title/heading làm ngữ cảnh; không dùng title/heading làm quote nếu không tồn tại trong `clean_text`. Nếu câu hoặc hoạt động bị chia qua ranh giới chunk và thiếu ngữ cảnh, giữ kết quả cần review; không ghép thành quote giả. Gộp ứng viên trùng trong cùng trang theo evidence/vị trí và hoạt động, giữ một tín hiệu nhiều topic cho cùng hoạt động.
  - `[!]` **Hải & Phước:** Giới hạn token thực tế, số lần gọi và usage cần cấu hình theo model được duyệt; khi vượt giới hạn phải ghi nhận chunk chưa xử lý. Chưa tự cắt tiếp nội dung rồi báo toàn trang đã phân loại thành công.
- `[x]` **Xác nhận với Dũng:** Các trường metadata (`canonical_url`, `content_hash`, `published_at`, `crawl_status`, `crawl_error`) đã khớp với thiết kế bảng `website_pages` trong Supabase chưa?
  - **Phản hồi Dũng (Đã khớp):** Đồng ý bổ sung đầy đủ các cột `canonical_url`, `content_hash`, `published_at`, `crawl_status`, `crawl_error`, `page_type`, `language`, `low_context` vào bảng `website_pages` trong `sql/001_initial_schema.sql`. Khóa unique là `(company_id, canonical_url)`.
  - **Phản hồi Phước (Đã đối chiếu):** Khớp với `app/contracts.py`; đề xuất Dũng bổ sung thêm `processing_status` và `detection_version` vào `website_pages` để hỗ trợ reprocessing khi `content_hash` hoặc `detection_version` thay đổi.

## 3.5. Demand Detection – Phát hiện nhu cầu đào tạo

**Mục tiêu:** Xác định nội dung nào thực sự thể hiện tín hiệu liên quan đến nhu cầu đào tạo.

Đây là thành phần quan trọng nhất về mặt nghiệp vụ của Sellbird.

Không phải mọi nội dung liên quan đến Data hay AI đều có giá trị như nhau.

Ví dụ:

| Nội dung phát hiện | Đánh giá ban đầu |
|---|---|
| Tìm đơn vị đào tạo Power BI cho nhân viên | Nhu cầu trực tiếp |
| Có kế hoạch đào tạo AI nội bộ | Cần phân tích ngữ cảnh để xác định nhu cầu bên ngoài hay nội bộ |
| Đang triển khai chuyển đổi số | Tín hiệu gián tiếp |
| Tuyển Data Analyst | Chưa đủ cơ sở xác định nhu cầu đào tạo |
| Công ty cung cấp khóa học AI cho khách hàng | Nhà cung cấp đào tạo, không phải khách hàng mua dịch vụ trong tín hiệu này |

### Cách xử lý Hybrid

Sellbird sử dụng hai lớp phân tích:

**Lớp 1 – Rule-based**

Bộ quy tắc kiểm tra từ khóa, cụm từ và điều kiện liên quan đến nhu cầu đào tạo.

Ví dụ:

- training employees.
- tìm đơn vị đào tạo.
- corporate training.
- đào tạo nội bộ.
- AI workshop.
- nâng cao năng lực phân tích dữ liệu.

Rules giúp nhận diện các đoạn có khả năng liên quan và xử lý những điều kiện rõ ràng theo T03/T04. Không loại toàn bộ trang chỉ vì URL là `/careers`, `/products` hoặc có một đoạn quảng bá; cùng một trang có thể chứa nhiều hoạt động và vai trò khác nhau. Cần đánh giá nguy cơ bỏ sót do bước lọc bằng tập mẫu positive, negative và ambiguous.

**Lớp 2 – AI Classification**

Những nội dung cần phân tích ngữ cảnh có thể được đưa vào AI khi provider, model và ngân sách thử nghiệm đã được PIC phê duyệt. Trước đó, xây dựng baseline Rules để có cơ sở so sánh chất lượng và chi phí.

AI hỗ trợ xác định:

- Doanh nghiệp đang có loại nhu cầu nào?
- Nhu cầu có liên quan đến đào tạo bên ngoài hay không?
- Chủ đề đào tạo là gì?
- Nội dung có thể hiện nhu cầu thực tế hay chỉ là tín hiệu gián tiếp?
- Đâu là đoạn nội dung chứng minh cho nhận định?

Kết quả AI dùng nhãn theo T03 và topic theo T04 hiện hành. Ý nghĩa nghiệp vụ của các nhãn do Tuyển phê duyệt sau khi team review.

Nếu AI không được cấu hình hoặc gặp lỗi, hệ thống cần có phương án fallback phù hợp, không được tự tạo ra kết quả phân loại giả định.

**Đầu vào:**
- Nội dung văn bản đã làm sạch.
- Business Taxonomy.
- Topic Mapping.
- Bộ quy tắc nhận diện.
- AI Provider nếu được bật.

**Đầu ra:**
- Loại tín hiệu.
- Loại nhu cầu.
- Chủ đề liên quan.
- Mức độ rõ ràng.
- Đoạn bằng chứng.
- URL nguồn.
- Trạng thái phân loại.

**Người phụ trách chính:** Hải.

**Product/Business Owner:** Tuyển chịu trách nhiệm phê duyệt ý nghĩa nghiệp vụ của các nhãn và quy tắc phân loại.

### Đề xuất kỹ thuật Demand Detection (Hải)

```text
ProcessedPage
    → Rules nhận diện ứng viên và điều kiện rõ ràng
    → AI phân tích ngữ cảnh nếu được phê duyệt và cần thiết
    → Kiểm tra cấu trúc, nhãn, evidence và tính nhất quán
    → Tín hiệu hợp lệ chuyển sang Scoring & Deduplication
    → Kết quả chưa rõ, loại trừ hoặc lỗi được ghi nhận riêng để review/chạy lại
```

- Phân biệt hoạt động đào tạo nội bộ, nhu cầu thuê bên ngoài và tín hiệu công nghệ gián tiếp; không nâng `technology_adoption` thành nhu cầu mua đào tạo khi thiếu bằng chứng.
- Xác định `business_role` theo từng tín hiệu. Một doanh nghiệp có thể là provider ở hoạt động này và buyer ở hoạt động khác.
- Một trang có thể tạo **0–n tín hiệu**. Một hoạt động có nhiều topic vẫn là một tín hiệu; chỉ tách khi có các hoạt động khác nhau được evidence hỗ trợ.
- **Kiểm tra sau phân loại:** Kiểm tra sau phân loại áp dụng cho cả Rules và AI. Quote khớp văn bản chưa đủ: nội dung trích dẫn phải hỗ trợ đúng intent, status, role, qualification và topic được gán.

### Contract đầu ra và bàn giao sang Scoring (Hải)

Các nhóm dữ liệu đề xuất để bàn giao giữa Classification, Scoring và Storage:

| Nhóm dữ liệu | Nội dung bàn giao |
|---|---|
| Liên kết nguồn | `company_id`, `page_id`, `source_url` ánh xạ từ `canonical_url`, `page_title`, `content_hash` |
| Nhãn nghiệp vụ | `intent`, `demand_status` (ánh xạ `status` trong T03), `business_role`, `qualification`; `topics` là danh sách mã TOP01–TOP07 theo T04 |
| Bằng chứng và thời gian | `evidence_text`, `published_at` (có thể `null`), `fetched_at`, `detected_at` |
| Giải thích và chất lượng | Lý do phân loại/loại trừ, kết quả kiểm tra evidence, `confidence` nếu có; không tự đặt confidence cho kết quả không có căn cứ |
| Theo dõi kỹ thuật | Trạng thái xử lý detection, lý do cần review/lỗi, nguồn phân loại Rules/AI và phiên bản cấu hình phân loại |

`demand_status` mô tả giai đoạn nhu cầu theo T03 (`confirmed`, `planned`, `ongoing`, `completed`, `uncertain`, `unknown`). `processing_status` mô tả tiến độ xử lý trang/chunk; `review_status` mô tả nhu cầu kiểm tra kết quả. Không dùng trạng thái nghiệp vụ để biểu diễn timeout, refusal hoặc lỗi schema.

Scoring nhận các đặc trưng có bằng chứng và thông tin chất lượng; chính sách điểm, trọng số và ngưỡng thuộc T05 do Tuyển chốt. `confidence` không phải xác suất mua hàng và không thay thế tổng điểm. Kết quả bị loại trừ vẫn giữ lý do để đánh giá chất lượng nhưng không trở thành cơ hội đủ điều kiện.

### Detection output JSON và quy tắc tích hợp (Hải)

**Contract do Hải đề xuất cho H03/H07:** Detector trả một JSON object theo trang để gắn vào `ProcessedPage.detection_output`. Thông tin nguồn lấy từ pipeline, không để AI tự sinh ID, URL, hash hoặc phiên bản. JSON dưới đây là ví dụ synthetic minh họa contract, không phải mẫu website thực tế hoặc kết quả đánh giá.

Với `clean_text = "Company seeks an external AI training provider for employees."`, kết quả minh họa:

```json
{
  "schema_version": "detection-output-v2",
  "detection_version": "taxonomy-v1.topic-v1.training-demand-rules-v1.training-demand-chunk-v1.schema-v2.model-none.confidence-v0.chunk-v1",
  "company_id": "example-company",
  "page_id": "example-page",
  "source_url": "https://example.com/training",
  "content_hash": "7e435c9b428d4325983f563b075f257ecb89c3160aaaeac1b999d9e1f8e21cfb",
  "processing_status": "classified",
  "truncated": false,
  "unprocessed_char_count": 0,
  "chunk_results": [
    {
      "chunk_index": 0,
      "processing_status": "classified",
      "error_code": null
    }
  ],
  "signals": [
    {
      "intent": "looking_for_provider",
      "demand_status": "confirmed",
      "business_role": "buyer",
      "qualification": "direct_demand",
      "topics": [
        "TOP04"
      ],
      "evidence_text": "Company seeks an external AI training provider for employees.",
      "evidence_start": 0,
      "evidence_end": 61,
      "chunk_indexes": [
        0
      ],
      "evidence_validated": true,
      "classification_source": "rules",
      "confidence": null,
      "confidence_method": "not_calibrated",
      "review_status": "needs_review",
      "review_reasons": [
        "confidence_not_calibrated"
      ],
      "reason": "Explicit request for an external provider to train employees."
    }
  ],
  "errors": [],
  "chunk_layout_hash": "fb624d84fc5dd122bbeee93a27f4cb6c54b58483f6300cfcb4c7de3fc906ba6b",
  "processing_key": null,
  "chunk_reviews": []
}
```

- **Cấu trúc bắt buộc:** Các trường cấp trang như ví dụ; `chunk_results`, `signals`, `errors` luôn là mảng. Mỗi signal có các trường như ví dụ; `confidence` cho phép `null`. Từ chối sai kiểu dữ liệu, enum lạ hoặc trường ngoài schema; không tự ép output hỏng thành kết quả hợp lệ. Schema version thay đổi khi contract thay đổi.
- **Enum nghiệp vụ:** `intent` thuộc `looking_for_provider`, `internal_training`, `hiring_trainer_expert`, `workshop_event`, `technology_adoption`, `not_training_demand`. `business_role` thuộc `buyer`, `provider`, `partner`, `employer`, `unknown`; `qualification` thuộc `direct_demand`, `potential_demand`, `contextual_signal`, `excluded`. `demand_status` theo T03; `topics` là mảng mã TOP01–TOP07 không trùng, có thể rỗng khi không đủ căn cứ. Không dùng TOP07 thay cho thông tin bị thiếu.
- **Trạng thái kỹ thuật:** Dùng các giá trị hiện có trong `ProcessingStatus`: `pending`, `processed`, `partial_truncated`, `classified`, `skipped_unchanged`, `failed`. Chunk chỉ `classified` khi output của chunk đã qua kiểm tra cấu trúc và evidence; lỗi chunk là `failed`, chunk chưa gọi là `pending`. Không đánh dấu đồng loạt mọi chunk thành công chỉ vì callback trả một `dict`.
- **Tổng hợp theo trang:** Có chunk lỗi thì trang `failed`, giữ kết quả hợp lệ và trạng thái từng chunk để chạy lại phần lỗi; nếu không có lỗi nhưng bị cắt/chưa xử lý hết thì `partial_truncated`; chỉ `classified` khi toàn bộ nội dung trong phạm vi đã xử lý hợp lệ. `skipped_unchanged` chỉ dùng khi tái sử dụng được kết quả thành công đã lưu.
- **Phân biệt kết quả:** Với v2, `signals=[]`, `errors=[]`, `chunk_reviews=[]` và trang `classified` mới biểu diễn phân tích đủ mà không có tín hiệu. `chunk_reviews` không rỗng nghĩa là có nội dung chưa xác định được về nghiệp vụ, dù xử lý kỹ thuật đã hoàn tất; không diễn giải là âm tính. Cũng mảng rỗng nhưng `failed`/`partial_truncated` không chứng minh trang không có nhu cầu. Ứng viên có `qualification=excluded` giữ lý do để đánh giá, không trở thành cơ hội đủ điều kiện. `errors` chứa `chunk_index` (hoặc `null` nếu lỗi trang), `error_code`, `retryable`; không chứa secrets hoặc toàn bộ request API.
- **Review:** `review_status` thuộc `ready`, `needs_review`, `excluded`; nội dung loại trừ dùng `excluded`, nội dung chưa rõ hoặc chưa có confidence được kiểm chứng dùng `needs_review`. `classification_source` thuộc `rules`, `ai`, `hybrid`. Trạng thái review không thay thế nhãn T03 và không tự sửa `demand_status`.
- **Bàn giao:** Pipeline bổ sung `page_title`, `published_at`, `fetched_at`, `detected_at`, liên kết lần chạy từ nguồn tin cậy khi lưu; không yêu cầu AI điền ngày còn thiếu. Chưa đưa SQL migration hoặc chọn AI provider vào contract này.
- `[x]` **Hải – triển khai schema/validator bước đầu (16/12/2026):** `app/detection/schema.py` cung cấp Pydantic `DetectionOutput` để đọc v1; kết quả mới dùng `DetectionOutputV2` và JSON Schema qua `DetectionOutputV2.model_json_schema()`; không tạo bản JSON schema riêng cần đồng bộ thủ công. `app/detection/validation.py` cung cấp `validate_detection_output(payload, page, expected_detection_version=...)` cho dict hoặc JSON string, kiểm tra nguồn/hash/chunk/quote và trả model hợp lệ. Sai cấu trúc phát sinh `pydantic.ValidationError`; sai nguồn/evidence phát sinh `DetectionValidationError` có mã lỗi, không sửa quote hoặc biến lỗi thành negative.
- **Giới hạn triển khai:** Validator xác minh chuỗi và nguồn, chưa tự chứng minh ngữ nghĩa buyer demand hoặc phát hiện mọi timeline/budget/contact suy diễn trong lời giải thích. Chưa có threshold được duyệt nên API validator hiện từ chối `review_status=ready`; kết quả hợp lệ vẫn để review. Pipeline H07 nay gọi validator trước khi lưu/cập nhật thành công; đợt H03/H05 trước chỉ cung cấp module độc lập.
- `[x]` **Hải – baseline Rules và prompt (đợt 2, 16/12/2026):** `assess_rules(page, chunk_index)` trong `app/detection/rules.py` trả ứng viên cho mẫu tiếng Việt/Anh rõ chủ thể ngôi thứ nhất: tìm provider cho nhân viên, đào tạo nội bộ có kế hoạch/đã hoàn thành, quảng bá khóa học và tuyển dụng thông thường. Các ca khác giữ `review_reasons`, gồm phủ định, chủ thể bên thứ ba, nhiều hoạt động/câu, thời điểm hoặc topic/qualification còn `[!]`; không xem “không match rule” là kết luận âm tính. Baseline hiện không bao phủ đầy đủ sáu intent hoặc mọi cách diễn đạt.
- **Prompt H03:** `build_chunk_messages(page, chunk_index)` trong `app/detection/prompt.py` tạo chỉ dẫn và dữ liệu website tách riêng; giới hạn mặc định 4.000 ký tự/chunk, vượt giới hạn thì báo lỗi, không cắt âm thầm. Prompt có phiên bản `PROMPT_VERSION`, Rules có `RULES_VERSION`; H07 phải đưa các phiên bản này vào `detection_version`. Chưa chọn provider/model, chưa có token budget hoặc gọi API trả phí.
- **Phản hồi theo chunk:** `ChunkAssessment`/`CandidateSignal` trong `app/detection/candidates.py` là kiểu trung gian nội bộ của H03, không thay page-level JSON contract phía trên. Model chỉ trả nhãn, quote/offsets **cục bộ chunk**, reason và `review_reasons`; không được điền metadata nguồn, confidence hoặc trạng thái thành công. `parse_chunk_response(...)` kiểm tra schema/quote, nhận refusal tường minh qua tham số `refusal`, phát sinh `ChunkResponseError` cho refusal/response rỗng; sai JSON/schema/evidence không chuyển thành negative.
- **Bàn giao H07:** `materialize_assessment(..., source="rules" hoặc "ai")` kiểm chứng quote rồi đổi offsets về cấp trang, đặt confidence `null`/review theo policy hiện tại. Phải giữ cả `assessment.review_reasons` khi tổng hợp; danh sách signal trả riêng không chứng minh đã phân loại đủ chunk/trang. `RulesPageDetector` trong `app/detection/engine.py` đã tổng hợp kiểu trung gian và cắm vào `PipelineOrchestrator.detector`; lý do review theo chunk được giữ trong output v2 thay vì biến ca không có nhãn thành âm tính.
- `[!]` **Phước & Dũng – persistence thực:** Review tích hợp H07, ánh xạ `evidence_text` sang `evidence_quote`, lưu nguyên output v2 cùng chunk reviews/errors và metadata checkpoint. Nhánh `feat/dung-d04-schema-update` đã đề xuất các trường Detection/JSONB nhưng chưa merge tại lúc kiểm tra; không tự merge hoặc sửa migration của Dũng. Chưa nghiệm thu lưu/truy xuất Supabase thực.

### Tích hợp H07 và schema v2 (Hải)

- **V2:** Bổ sung `chunk_reviews` để giữ nội dung mơ hồ không tạo signal, `chunk_layout_hash` để phát hiện thay đổi văn bản/offsets/chunk và `processing_key` để gắn kết quả với cấu hình pipeline. Bộ đọc vẫn nhận v1; callback trả dict tùy ý hoặc JSON sai schema không được coi là thành công. `processing_status=classified` của v2 xác nhận đã phân tích chunk, không xác nhận người review đã duyệt mọi nhãn.
- **Checkpoint:** `processing_key` kết hợp chế độ extraction/Detection, Detection version, giới hạn chunk, cờ bật callback và `downstream_version`. Thay logic callback/lưu/chấm điểm phải đổi `downstream_version`; thay logic phân loại phải đổi `detection_version`. Rerun cùng `scan_run_id` là resume, chỉ bỏ qua company completed có key khớp; muốn quét nội dung mới trên website phải bắt đầu một run mới.
- **Resume theo chunk:** Khi nguồn, version, key và layout giữ nguyên, `RulesPageDetector.detect(page, previous_output=...)` dùng lại chunk đã phân tích/ground thành công và review tương ứng, chỉ gọi lại chunk lỗi. Khi nội dung/layout/version/key thay đổi hoặc cache hỏng thì xử lý lại; không mất dữ liệu nguồn hoặc tự sửa quote.
- **Kết quả và lỗi:** Gộp quan sát có cùng vị trí evidence/nhãn/topic từ các chunk chồng lấn; nếu nhãn/topic mâu thuẫn thì giữ lý do review thay vì chọn một bên hoặc nhân signal. Không đoán các vị trí/sự kiện khác nhau là một. Failed/partial phản ánh chưa hoàn tất kỹ thuật; review-only phản ánh nghiệp vụ chưa xác định. `companies_partial` đếm company partial riêng với `companies_failed`, không cộng vào số company hoàn tất; xem `domain_results.status` để phân biệt. `pages_processed` đếm trang đã lưu kết quả xử lý, không đồng nghĩa số trang Detection thành công.
- **CLI:** `.venv/Scripts/python.exe scripts/crawl_sample.py https://example.com --detect-rules` chạy crawler → processing → Rules → validator → checkpoint in-memory và in JSON (thay URL bằng nguồn doanh nghiệp đã xác minh khi thử thực tế). Không gọi AI. Exit code 0/1/2 lần lượt completed/failed/partial; CLI này chưa phải workflow Supabase production.
- **Bàn giao store:** `get_company_status` cần giữ key tại thời điểm hoàn tất; `save_processed_page` phải commit kết quả và checkpoint cùng nhau. Callback có thể được gọi lại sau lỗi nên các ghi downstream phải idempotent. Metadata chưa lưu hoặc checkpoint cũ không đủ thông tin thì xử lý lại, không suy ra hoàn tất. Thử nghiệm hiện dùng in-memory, không thêm backend thay thế Supabase hoặc tự lấy secrets.

### Review PR #2 của Dũng – bàn giao Detection (Hải, 16/12/2026)

- `[x]` **Phạm vi:** Đối chiếu PR [#2](https://github.com/BuiDinhTuyen24/sellbird_b2b_scanner/pull/2), commit `f3ed994`, với H07 trên `main` (`e20e645`). SQL đã sửa mặc định company-run thành `pending`, bổ sung `running`, các enum `demand_status`/`business_role`/`qualification`, confidence số nullable, evidence offsets và `detection_output JSONB`. Đây là review code/contract, chưa xác nhận migration hoặc Supabase thực.
- `[x]` **Kiểm thử kết hợp:** 122/122 unit tests offline (118 trên main sau bổ sung chặn đầu vào, cộng 4 test Discovery của PR). Nạp module/test/config Discovery tạm để kiểm tra cùng code hiện hành; không merge PR hoặc tạo bản sao tài liệu. Các test hiện có chưa chứng minh xác minh website chính chủ hoặc lưu checkpoint bền vững.
- `[!]` **Dũng – xác minh chính chủ:** `app/discovery/verifier.py::normalize_and_dedup_results` gắn `verified` sau chuẩn hóa/lọc danh sách domain, chưa kiểm tra homepage/nhận diện thương hiệu theo mục 3.2. Tái hiện: title `FPT - Dao tao AI` với `https://unrelated-company.vn/news` vẫn được xác minh. Giữ ứng viên `unverified` khi chưa đủ bằng chứng; bổ sung bước xác minh và test tên/domain không khớp trước khi nối Discovery vào pipeline.
- `[!]` **Dũng – URL nguồn:** Cùng hàm chấp nhận `ftp://example.com/file`, đổi thành `https://example.com` rồi gắn `verified`. Cần từ chối scheme ngoài HTTP/HTTPS trước chuẩn hóa, giữ provenance và kiểm tra truy cập/redirect qua HTTP client an toàn. Hai ca tái hiện này là thiếu sót ngoài 4 test hiện có, không phải test chất lượng đã đạt.
- `[x]` **Hải – chặn tại pipeline:** Orchestrator từ chối target có trạng thái `unverified` trước cả resume và gọi crawler; ghi company `failed` với mã `company_unverified`, không tạo Detection/signal và vẫn xử lý các company hợp lệ khác. Hai regression tests bao phủ cả checkpoint completed cũ. Chặn này dựa vào trạng thái đầu vào, không thay thế bước xác minh và không phát hiện trường hợp Discovery gắn nhầm `verified`.
- `[!]` **Dũng & Phước – ánh xạ H07:** SQL PR chưa có cột riêng cho `processing_key` ở page/company/run hoặc `companies_partial` ở run. Key/layout cấp trang có thể lấy từ JSON v2 khi Detection bật, nhưng extraction-only không có output này; company cũng chưa có vị trí lưu key hoàn tất. Cần thống nhất ánh xạ bền vững bằng cột/JSON phù hợp và round-trip adapter; key chưa lưu phải trả `None`, xử lý lại thay vì suy ra key hiện hành. Giữ `companies_partial` tách failed, giữ nguyên `chunk_reviews`/errors và ánh xạ `evidence_text` → `evidence_quote`.
- `[!]` **Dũng – database đã tồn tại:** `CREATE TABLE IF NOT EXISTS` trong `001_initial_schema.sql` chỉ tạo bảng còn thiếu, không đổi bảng/cột/constraint cũ (ví dụ `confidence TEXT` → số hoặc mặc định status). Nếu schema cũ đã chạy, cần migration nâng cấp có kiểm tra/chuyển đổi dữ liệu; nếu database mới, xác nhận và kiểm thử tạo mới. Chưa có bằng chứng SQL đã được áp dụng; không tự xóa hoặc tạo lại bảng.
- **Kết luận:** Hải đã hoàn thành vòng review và bổ sung guard thuộc H07. PR #2 còn các điểm trên để Dũng/Phước xử lý; chưa sign-off tích hợp, chưa merge và chưa nghiệm thu Supabase. Tuyển vẫn chốt các nhãn/threshold/model/ngân sách còn mở theo T03–T06.

### Confidence và review threshold đề xuất (Hải)

- **Thang điểm:** `confidence` là số trong `[0, 1]` hoặc `null`, đánh giá độ chắc chắn của phân loại, không phải điểm ưu tiên hay xác suất mua hàng. Chưa có dữ liệu hiệu chuẩn thì để `null`; điểm tự khai của AI không được mặc định là confidence đã kiểm chứng.
- **Cách xây dựng:** Trước hết ghi mức rõ ràng của intent/role/topic, kết quả evidence validation và các lỗi/mâu thuẫn làm đặc trưng đánh giá. Trên tập mẫu có nhãn do người review xác nhận, ước lượng độ chính xác theo nhóm rule hoặc khoảng điểm model; dùng một tập độc lập để kiểm tra confidence có phản ánh tỷ lệ đúng hay không. Ghi `confidence_method` và phiên bản vào cấu hình Detection.
- **Điều kiện bắt buộc:** Evidence sai/thiếu, vai trò chưa rõ, output không hợp lệ, nội dung thiếu ngữ cảnh hoặc trang xử lý chưa đủ không được vượt cổng chất lượng nhờ confidence cao. Kết quả Rules và AI đều chịu cùng kiểm tra.
- **Ngưỡng thử nghiệm:** Đề xuất so sánh các ngưỡng `0.70`, `0.80`, `0.90` trên tập đánh giá; đo precision, recall, tỷ lệ cần review và lỗi bỏ sót ở từng mức, tách Rules/AI và từng intent. Chưa bật tự động chuyển `ready` theo một con số khi chưa có dữ liệu.
- `[!]` **Tuyển & Hải:** Tuyển chốt confidence threshold, mức precision/recall chấp nhận được và điều kiện chuyển kết quả Rules sang scoring sau khi xem báo cáo thực nghiệm. Đề xuất ngưỡng trong T02 chưa phải quyết định production.

### Trích xuất và xác thực Evidence (Hải)

- **Trích đoạn nguyên văn:** `evidence_text` phải là trích đoạn liên tục tồn tại nguyên văn trong `clean_text` đã chuẩn hóa của đúng `page_id` và `content_hash`. Áp dụng độ dài Tuyển đã xác nhận ở T03: 1–3 câu hoặc một đoạn văn đủ ngữ cảnh. Tóm tắt hoặc dấu `...` do classifier thêm vào không được dùng làm quote nguyên văn.
- **Kiểm tra vị trí:** Bắt buộc `0 <= evidence_start < evidence_end <= len(clean_text)` và `clean_text[evidence_start:evidence_end] == evidence_text`; quote phải nằm trong vùng chunk được tham chiếu. Offsets cấp trang được tính từ offsets chunk và vị trí quote, không tìm lần xuất hiện đầu tiên tùy ý khi câu lặp lại. Sai vị trí/quote thì không phát hành signal hợp lệ; ghi lỗi và giữ nội dung để review/xử lý lại.
- **Đối chiếu đoạn:** Khi chia đoạn gửi AI, giữ tham chiếu về vị trí trong `clean_text` để kiểm tra và tránh tạo hai tín hiệu từ các đoạn chồng lấn. Không ghép câu ở các vùng khác nhau thành một quote.
- **Truy xuất nguồn gốc:** Giữ `source_url` và bản nội dung tương ứng với hash để có thể kiểm tra lại; không đối chiếu quote cũ với một bản trang đã bị ghi đè.
- Quote thiếu, không khớp hoặc không đủ ngữ cảnh không được dùng để xác nhận nhu cầu trực tiếp. Ghi lý do để review; không tự sửa lời AI thành bằng chứng không có trong nguồn.
- Không suy diễn timeline, ngân sách hoặc người liên hệ. `published_at` không xác định thì giữ `null`; không lấy `fetched_at` hoặc `detected_at` thay ngày đăng.
- **Tính nhất quán nghiệp vụ:** Evidence khớp văn bản nhưng chưa đủ cơ sở xác định intent, role hoặc qualification thì giữ trạng thái chưa xác định theo T03; không tự thay đổi định nghĩa nghiệp vụ.

### Đánh giá chất lượng và giới hạn dữ liệu (Hải)

- **Tập dữ liệu đánh giá (H02):** Chuẩn bị tập mẫu website công khai có URL, nội dung nguồn, nhãn chuẩn và lý do; bao gồm positive, negative và ambiguous, tiếng Việt/Anh, buyer/provider, tuyển dụng, hoạt động đã hoàn thành, nhiều topic và nhiều hoạt động trên một trang.
- **Đánh giá chất lượng (H06):** So sánh baseline Rules với phương án Hybrid trên cùng tập đánh giá độc lập với các ví dụ dùng để chỉnh prompt/rules. Báo cáo precision/recall, false positive/false negative theo nhãn, tỷ lệ evidence khớp và tỷ lệ output lỗi/không đủ căn cứ; ghi rõ cỡ mẫu và phiên bản cấu hình.
- **Thiết kế tập đánh giá:** Mỗi mẫu lưu URL chính thức, snapshot `clean_text`/hash, ngày thu thập, nhãn kỳ vọng T03/T04, evidence offsets và lý do do người review xác nhận. Tách mẫu phát triển với mẫu đánh giá; các chunk cùng trang hoặc cùng sự kiện không nằm ở hai tập để tránh rò rỉ. Mẫu synthetic chỉ kiểm tra contract/case lỗi, báo cáo tách khỏi dữ liệu website thực tế.
- `[!]` **Hải – dữ liệu thử nghiệm:** Chưa có tập website gán nhãn và báo cáo đo trong phần cập nhật này; H02/H06 tiếp tục theo phân công. Không tick hoàn thành evaluation hoặc dùng ví dụ JSON để tuyên bố đạt chất lượng.
- Theo dõi riêng trang không đọc được, trang bị bỏ qua và nội dung thiếu ngữ cảnh. Không tính lỗi crawl, lỗi AI hoặc phần nội dung chưa đọc thành `not_training_demand`.
- **Giới hạn nguồn dữ liệu:** Hải đồng ý đề xuất tại mục 3.3 về MVP xử lý HTML tĩnh; lưu URL PDF/DOCX để theo dõi nhưng chưa phân tích nội dung, ghi nhận `js_rendered_skipped` cho trang bắt buộc render JavaScript. Liên kết tài liệu tự nó chưa phải evidence về nội dung bên trong.
- `[x]` **Phạm vi nguồn đã chốt (Tuyển):** HTML tĩnh; JavaScript rendering bỏ qua với `js_rendered_skipped`; PDF/DOCX lưu URL và metadata, không phân tích nội dung. Tiếp tục đo tỷ lệ bỏ qua, đặc biệt tài liệu mời thầu/RFP.
- `[!]` **Hải & Tuyển:** Chốt tập đánh giá, cách gán nhãn và ngưỡng nghiệm thu sau thử nghiệm; chưa cam kết chỉ số chất lượng khi chưa có kết quả đo.

### Các ca cần kiểm chứng khi tích hợp Detection (Hải – phối hợp Phước, Dũng)

| Tình huống | Kết quả cần đạt |
|---|---|
| Tìm đối tác AI cho nhân viên, quote đúng | `looking_for_provider`, `buyer`, `direct_demand`, TOP04; chỉ được `ready` sau khi qua cổng review đã duyệt |
| Một chương trình SQL và Power BI | Một tín hiệu có TOP02 và TOP03, không tạo hai lead |
| Quote bịa, lệch offsets hoặc nhãn ngoài enum | Output không hợp lệ; ghi lỗi chunk, không tạo tín hiệu đã xác nhận |
| Một chunk lỗi, các chunk khác thành công | Lưu kết quả từng chunk, trang `failed`; chạy lại phần lỗi, không bỏ qua do hash/version giữ nguyên |
| Nội dung vượt 10 chunks hoặc có chunk chưa gọi | `partial_truncated`, giữ số ký tự chưa đọc; không kết luận toàn trang âm tính |
| Đã xử lý đủ nhưng không có tín hiệu | `classified`, `signals=[]`, `errors=[]`; khác lỗi và trang bị cắt |
| Hash giữ nguyên nhưng taxonomy/rules/chunk policy đổi | Phiên bản Detection đổi, xử lý lại với nội dung nguồn tương ứng |
| Callback trả `{}` hoặc JSON lỗi nhưng không ném exception | Validator từ chối; không đánh dấu toàn bộ chunk `classified` |

Các ca trên là tiêu chí kiểm thử đề xuất, chưa phải báo cáo test đã chạy hoặc nghiệm thu production.

## 3.6. Scoring & Deduplication – Đánh giá và loại bỏ trùng lặp

**Mục tiêu:** Xác định tín hiệu nào nên được ưu tiên và tránh ghi nhận cùng một thông tin nhiều lần.

Sau khi nhận diện nhu cầu, hệ thống cần đánh giá chất lượng từng tín hiệu.

Khung điểm nghiệp vụ đang được đề xuất trong T05:

| Tiêu chí | Trọng số đề xuất |
|---|---:|
| Intent Clarity – Độ rõ ràng của nhu cầu | 35 |
| Topic Fit – Mức độ phù hợp chủ đề | 20 |
| Evidence Quality – Chất lượng bằng chứng | 20 |
| Freshness – Độ mới của thông tin | 15 |
| Company Fit – Mức độ phù hợp doanh nghiệp | 10 |
| **Tổng** | **100** |

**Lưu ý:** Đây là khung điểm dự thảo trong T05, chưa phải quyết định đã được cả team phê duyệt. Topic Fit phụ thuộc vào taxonomy trong T04. Quy tắc và trọng số cuối cùng sẽ được chốt sau khi hoàn thiện T04 và T05.

Điểm số giúp sắp xếp thứ tự ưu tiên, không có nghĩa doanh nghiệp chắc chắn sẽ mua dịch vụ.

### Deduplication

Hệ thống cần phát hiện các trường hợp:

- Một doanh nghiệp được tìm thấy từ nhiều truy vấn khác nhau.
- Một URL được thu thập nhiều lần.
- Một nội dung được đăng lại hoặc xuất hiện ở nhiều trang.
- Một tín hiệu đã tồn tại nhưng được phát hiện lại trong lần quét tiếp theo.

Cần phân biệt:

- **Company deduplication:** Hai bản ghi thực chất là cùng một doanh nghiệp.
- **Page deduplication:** Hai bản ghi thực chất là cùng một trang nội dung.
- **Signal deduplication:** Hai bản ghi phản ánh cùng một tín hiệu nhu cầu.

Một doanh nghiệp có thể có nhiều tín hiệu khác nhau. Vì vậy, không được gộp tất cả tín hiệu của một doanh nghiệp thành một bản ghi duy nhất.

**Đầu vào:** Các tín hiệu đã được phân loại và bằng chứng tương ứng.

**Đầu ra:**
- Điểm ưu tiên.
- Trạng thái trùng lặp.
- Tín hiệu được giữ lại.
- Thông tin liên kết với bản ghi đã tồn tại.

**Người phụ trách:** Tuyển phụ trách chính sách nghiệp vụ và scoring; Hải phụ trách logic đánh giá chất lượng phân loại; Dũng phụ trách cơ chế lưu trữ và chống trùng ở database.

## 3.7. Data Storage – Lưu trữ dữ liệu

**Mục tiêu:** Lưu lại dữ liệu đã xử lý để có thể tra cứu, đánh giá và sử dụng trong các giai đoạn tiếp theo.

Sellbird sử dụng một Supabase project riêng.

Các nhóm dữ liệu dự kiến:

| Nhóm dữ liệu | Nội dung |
|---|---|
| Companies | Thông tin doanh nghiệp |
| Website Pages | Các trang website đã thu thập |
| Training Signals | Các tín hiệu nhu cầu đào tạo |
| Scan Runs | Lịch sử từng lần chạy pipeline |
| Processing Logs | Trạng thái và lỗi trong quá trình xử lý |

Các nhóm trên là mô hình dữ liệu ở mức khái niệm. Cấu trúc bảng, khóa chính, quan hệ và index sẽ được Dũng cụ thể hóa trong thiết kế database.

Một số nguyên tắc:

- Dữ liệu phải có khả năng truy xuất nguồn gốc.
- Một doanh nghiệp có thể có nhiều trang và nhiều tín hiệu.
- Lưu lại thời điểm phát hiện và thời điểm thu thập.
- Có thể cập nhật thông tin cũ mà không tạo bản ghi trùng.
- Lưu trạng thái xử lý để hỗ trợ chạy lại khi cần.

**Người phụ trách chính:** Dũng.

### Thiết kế đề xuất Supabase Schema & Idempotency (Dũng)

Triển khai bằng SQL migration chuẩn hóa tại `sql/001_initial_schema.sql` trên một Supabase project riêng biệt (tách hoàn toàn khỏi MCNA Radar Leads):

| Bảng | Khóa chống trùng (Unique) | Các trường chính |
|---|---|---|
| `companies` | `normalized_domain` | `company_id`, `company_name`, `normalized_domain`, `official_url`, `verification_status`, `industry`, `discovery_source`, `discovery_query`, `first_discovered_at`, `last_scanned_at` |
| `website_pages` | `(company_id, canonical_url)` | `page_id`, `company_id`, `url`, `canonical_url`, `title`, `clean_text`, `content_hash`, `page_type`, `language`, `published_at`, `fetched_at`, `http_status`, `crawl_status`, `crawl_error`, `low_context` |
| `training_signals` | `(company_id, page_id, intent, evidence_hash)` | `signal_id`, `company_id`, `page_id`, `scan_run_id`, `intent`, `topics`, `evidence_quote`, `score`, `confidence`, `signal_status`, `rule_version`, `detected_at` |
| `scan_runs` | `scan_run_id` | `scan_run_id`, `trigger_type`, `status`, `started_at`, `finished_at`, `companies_attempted`, `companies_succeeded`, `companies_failed`, `pages_crawled`, `pages_processed`, `signals_count`, `usage_metadata` |
| `scan_run_companies` | `(scan_run_id, company_id)` | `scan_run_id`, `company_id`, `normalized_domain`, `status`, `pages_crawled`, `pages_processed`, `pages_unchanged`, `pages_js_skipped`, `error`, `updated_at` (phục vụ checkpoint/resume cho `CheckpointStore`) |

- **Upsert & Idempotency:** Mọi thao tác ghi đều dùng `ON CONFLICT ... DO UPDATE` để chạy lại không tạo bản ghi trùng và không ghi đè mất `first_discovered_at` hay lịch sử `training_signals`.
- `[x]` **Xác nhận với Tuyển:** Cấp thông tin Supabase project riêng cho Sellbird (`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` lưu qua GitHub Secrets, không commit vào repo) - **Đã cấp**
- `[x]` **Xác nhận với Phước:** Bảng `scan_run_companies` kết hợp `website_pages.content_hash` đáp ứng trực tiếp 4 phương thức của `CheckpointStore` trong `app/pipeline/orchestrator.py`. Nhờ Phước review trước khi chạy migration.
  - **Phước xác nhận:** Thiết kế bảng `website_pages` và `scan_run_companies` đã khớp trực tiếp với `CheckpointStore` (đã cập nhật `DomainRunResult` thêm `pending`/`running`, hỗ trợ resume và reprocessing theo `content_hash` + `detection_version`). Nhờ Dũng cập nhật `scan_run_companies.status` mặc định `pending` + thêm `running` (theo chỉ đạo của Tuyển) và bổ sung `processing_status`, `detection_version` vào `website_pages`.

# 4. Luồng dữ liệu tổng thể

Phần này mô tả một ví dụ xuyên suốt để mọi thành viên dễ hình dung cách dữ liệu đi qua hệ thống.

Giả sử Sellbird tìm thấy doanh nghiệp ABC.

### Bước 1: Phát hiện doanh nghiệp

Search Provider trả về:

```text
Company: ABC
Website: https://abc.vn
```

### Bước 2: Xác minh website

Hệ thống kiểm tra và xác định `abc.vn` là website chính thức của ABC.

Nếu không đủ cơ sở xác minh, doanh nghiệp không được đưa thẳng vào bước crawl như một website chính thức đã xác nhận.

### Bước 3: Thu thập nội dung

Crawler tìm thấy trang:

```text
https://abc.vn/news/ai-training
```

### Bước 4: Làm sạch nội dung

Hệ thống trích xuất được:

```text
Title:
AI Training Program

Content:
ABC is looking for an external training
partner to improve AI capabilities
among its employees.
```

### Bước 5: Phân loại tín hiệu

Rules nhận diện các cụm từ liên quan đến:

- External training partner.
- AI capabilities.
- Employees.

AI tiếp tục phân tích ngữ cảnh và đưa ra kết quả minh họa:

```text
Company: ABC
Intent: looking_for_provider
Topic: AI
Demand status: confirmed
Evidence: ABC is looking for an external training
partner to improve AI capabilities
among its employees.
```

Đây là ví dụ minh họa cho kết quả phân loại, không phải cấu trúc JSON cuối cùng đã được chốt. Các nhãn và điều kiện phân loại cuối cùng phụ thuộc vào T03 và T04.

### Bước 6: Chấm điểm và kiểm tra trùng lặp

Hệ thống đánh giá tín hiệu theo bộ tiêu chí đã được thống nhất trong T05 sau khi hoàn thiện, kiểm tra xem tín hiệu tương tự đã tồn tại chưa.

### Bước 7: Lưu trữ

Kết quả được lưu vào Supabase và liên kết với doanh nghiệp, trang nội dung và lần quét tương ứng.

Khi hoàn thành, MCNA có thể xem được:

- Doanh nghiệp nào được phát hiện?
- Họ có tín hiệu nhu cầu gì?
- Nhu cầu liên quan đến chủ đề nào?
- Vì sao hệ thống đánh giá như vậy?
- Bằng chứng nằm ở đâu?
- Tín hiệu được phát hiện khi nào?

# 5. Pipeline Orchestration – Điều phối hệ thống

Các module ở trên cần một thành phần điều phối để thực hiện đúng thứ tự.

Có thể hiểu Orchestrator là bộ phận quản lý toàn bộ quy trình.

Nó chịu trách nhiệm:

- Khởi tạo một lần chạy mới.
- Gọi các module theo đúng trình tự.
- Truyền dữ liệu giữa các module.
- Ghi nhận trạng thái từng công đoạn.
- Xử lý lỗi và retry.
- Lưu checkpoint để có thể tiếp tục khi cần.
- Tổng hợp kết quả của một lần chạy.

## 5.1. Các trạng thái của một lần chạy

| Trạng thái | Ý nghĩa |
|---|---|
| pending | Đang chờ xử lý |
| running | Đang thực hiện |
| completed | Hoàn thành |
| partial | Hoàn thành một phần, có bước lỗi |
| failed | Thất bại |

Một lần chạy có thể xử lý hàng trăm doanh nghiệp. Nếu một website bị lỗi, không nên khiến toàn bộ pipeline dừng lại.

## 5.2. Xử lý lỗi

Một số tình huống dự kiến:

| Tình huống | Hướng xử lý |
|---|---|
| Search Provider lỗi | Ghi log, retry theo giới hạn |
| Website không truy cập được | Đánh dấu lỗi website, tiếp tục domain khác |
| Website không có sitemap | Thử phương án khám phá URL thay thế trong giới hạn |
| Trang không có nội dung phù hợp | Ghi nhận và bỏ qua phân loại sâu |
| AI API lỗi | Retry lỗi tạm thời có giới hạn; hết retry thì ghi lỗi, giữ trang chờ xử lý lại; kết quả Rules nếu có phải ghi rõ nguồn và đáp ứng điều kiện đã được duyệt |
| Supabase lỗi | Ghi nhận lỗi và không đánh dấu dữ liệu đã lưu thành công |
| Pipeline bị gián đoạn | Sử dụng checkpoint để chạy lại phần chưa hoàn thành |

Không được retry vô hạn vì có thể làm tăng chi phí và gây quá tải.

### Chính sách Retry, Checkpoint và Idempotency đề xuất (Phước)

- **Cách ly lỗi theo đơn vị nhỏ:** Pipeline chạy theo batch doanh nghiệp; lỗi ở một URL hoặc một domain chỉ ghi trạng thái lỗi cho đối tượng đó và tiếp tục xử lý các domain còn lại, không làm dừng toàn bộ `scan_run`.
- **Chính sách Retry:**
  - Retry tối đa **2–3 lần** với *exponential backoff* cho lỗi tạm thời (`Timeout`, lỗi kết nối mạng, HTTP `429`, `5xx`).
  - **Không retry** đối với `403`, `404`, `410`, lỗi SSRF (`UnsafeURLError`), login wall hoặc CAPTCHA/challenge.
- **Checkpoint & Khả năng chạy lại (Resumable):**
  - Mỗi lần chạy tạo một `scan_run_id` trên Supabase và cập nhật tiến độ theo từng `company_id` / bước xử lý (`pending` → `crawled` → `processed` → `classified` → `failed`).
  - Nếu GitHub Actions runner bị timeout hoặc gián đoạn, lần chạy tiếp theo đọc checkpoint gần nhất để chỉ xử lý các doanh nghiệp chưa hoàn thành.
- **Idempotency (Chống tạo dữ liệu trùng khi chạy lại):**
  - Doanh nghiệp khóa theo `normalized_domain`.
  - **Bổ sung từ review của Hải:** Trang web khóa theo `(company_id, canonical_url)`; chỉ bỏ qua phân loại lại nếu `content_hash` không đổi, đã có kết quả detection thành công và phiên bản cấu hình phân loại tương ứng không đổi. Lưu trang thành công chưa đồng nghĩa với phân loại thành công.
- `[!]` **Xác nhận với Dũng:** Thống nhất cấu trúc bảng/cột lưu trạng thái checkpoint (`scan_runs` và trạng thái xử lý theo từng company/page) trong Supabase để Orchestrator đọc/ghi nhất quán.
  - **Phản hồi Dũng (Đã đề xuất):** Dùng bảng `scan_runs` (tổng hợp lần chạy) + bảng `scan_run_companies` (trạng thái từng company theo `scan_run_id`) + cột `content_hash` trên `website_pages`, khớp 1-1 với `CheckpointStore` (`get_page_content_hash`, `save_processed_page`, `mark_company_status`, `is_company_completed`).

### Chính sách lỗi và chạy lại Demand Detection đề xuất (Hải)

- **Khi chưa bật AI:** Phân biệt AI chưa được cấu hình/bật với lỗi trong một lần gọi AI. Khi chưa bật AI, chạy baseline Rules và ghi rõ giới hạn; trường hợp Rules chưa đủ căn cứ giữ để review.
- **Lỗi tạm thời:** Với timeout, lỗi kết nối hoặc giới hạn dịch vụ tạm thời: retry có giới hạn theo cấu hình và ngân sách đã duyệt. Khi hết retry, ghi lỗi kỹ thuật, giữ trang có thể chạy lại và tiếp tục các trang/domain khác.
- **Output không hợp lệ:** Với refusal, JSON không hợp lệ, nhãn ngoài schema hoặc evidence sai: không nhận output là phân loại thành công; ghi rõ lý do và chuyển review/xử lý lại theo chính sách được duyệt, không retry vô hạn.
- Không biến lỗi thành `not_training_demand`, không tự gán confidence, không tự sinh tín hiệu nhu cầu. Nếu giữ kết quả Rules thì phải xác thực evidence và ghi rõ nguồn; việc đưa sang scoring phụ thuộc điều kiện tại mục 3.5.
- `[x]` **Hải – sửa luồng H07:** `PipelineOrchestrator` đã kiểm chứng output trước khi lưu, giữ trạng thái từng chunk, không bỏ qua failed/partial và không đánh dấu company hoàn tất khi Detection/callback/store lỗi. Callback chạy trên snapshot riêng trước checkpoint thành công; lỗi một URL không dừng các URL khác. Kiểm thử offline đã bao phủ các lỗi từng bị ghi nhận ở bản `70b3ab7`; nghiệm thu Supabase vẫn chờ adapter/migration của Dũng.
- **Phiên bản Detection (Hải):** `detection_version` định danh cấu hình gồm taxonomy, topic mapping, rules, prompt/schema, model khi có AI, chính sách chunk và confidence. Thay đổi thành phần ảnh hưởng kết quả phải đổi phiên bản dù `content_hash` giữ nguyên. `schema_version` chỉ mô tả cấu trúc JSON, không thay thế `detection_version`. Khi schema chỉ đổi cách biểu diễn, có thể migrate thay vì gọi AI lại nếu được các owner xác nhận.
- `[!]` **Phước & Dũng – checkpoint bền vững:** Lưu/truy xuất kết quả và checkpoint nguyên tử, dựa trên `(company_id, canonical_url, content_hash, detection_version)` cùng `processing_key` và `chunk_layout_hash`. Adapter cần trả `PageCheckpoint.detection_output` để dùng lại chunk tốt; key công ty không lưu/không biết phải giữ `None`, không tự điền key hiện tại để bỏ qua công việc. Dũng chốt upsert/lịch sử và ánh xạ metadata vào Supabase; `InMemoryCheckpointStore` mới chứng minh luồng offline, chưa chứng minh phục hồi qua các GitHub Actions runner.

# 6. Cơ chế chạy hệ thống

MVP dự kiến sử dụng GitHub Actions để khởi chạy pipeline.

Có hai phương thức:

**1. Manual Run**

Thành viên có thể chủ động chạy hệ thống khi cần kiểm thử hoặc kiểm tra kết quả.

**2. Scheduled Run**

Hệ thống có thể chạy tự động theo lịch được cấu hình.

Tuy nhiên, tần suất vận hành production chưa được quyết định. Tần suất sẽ được đánh giá sau MVP và đưa vào đề xuất ngân sách.

Một điểm cần lưu ý: GitHub Actions chỉ cung cấp môi trường thực thi theo từng lần chạy, không phải máy chủ hoạt động liên tục. Vì vậy, dữ liệu và trạng thái cần được lưu ở Supabase để không bị mất khi runner kết thúc.

### Đề xuất kỹ thuật GitHub Actions (Dũng)

- Workflow đặt tại `.github/workflows/sellbird_scan.yml`, hỗ trợ cả `workflow_dispatch` (chạy tay có tham số như `max_companies`, `dry_run`) và `schedule` (cron).
- Bật `concurrency` (tránh 2 lần chạy đè nhau) và `timeout-minutes` phù hợp (ví dụ 30–45 phút) để không treo runner.
- Toàn bộ khóa bí mật (`SERPER_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`) cấu hình trong GitHub Repository Secrets, không lưu trong repo.
- Xuất Run Summary (số công ty, số trang, số signal, lỗi, ước tính quota) trực tiếp vào `GITHUB_STEP_SUMMARY` sau mỗi lần chạy.

# 7. Phân chia trách nhiệm theo module

| Module / Công việc | Owner | Phạm vi trách nhiệm |
|---|---|---|
| Company Discovery | Dũng | Search Provider, truy vấn tìm kiếm, chuẩn hóa doanh nghiệp |
| Website Verification | Dũng | Xác minh domain và thông tin doanh nghiệp |
| Website Crawler | Phước | Thu thập website, sitemap, robots và nội dung |
| Content Processing | Phước | Làm sạch, chuẩn hóa và xử lý nội dung |
| Demand Classification | Hải | Rules, AI classification, trích xuất bằng chứng |
| Evaluation & Quality | Hải | Bộ dữ liệu đánh giá, đo lường chất lượng |
| Scoring Policy | Tuyển | Tiêu chí và trọng số ưu tiên |
| Business Taxonomy | Tuyển | Định nghĩa ý nghĩa nghiệp vụ của nhu cầu |
| Topic Mapping | Tuyển | Định nghĩa chủ đề và quy tắc nghiệp vụ |
| Pipeline Integration | Phước | Điều phối các bước xử lý và tích hợp module |
| Supabase & Data Infrastructure | Dũng | Database, migration, upsert và lưu trữ |
| Product Acceptance | Tuyển | Kiểm tra kết quả theo yêu cầu sản phẩm |

Mỗi công việc có một Owner chịu trách nhiệm chính. Các thành viên khác có thể hỗ trợ hoặc review nhưng không làm thay đổi quyền sở hữu công việc.

# 8. Các nguyên tắc dữ liệu cần thống nhất

Để các module có thể tích hợp với nhau, team cần tuân thủ một số quy tắc chung.

## 8.1. Company là đối tượng trung tâm

Mỗi doanh nghiệp cần có một định danh ổn định.

Một doanh nghiệp có thể:

- Có nhiều website hoặc domain liên quan.
- Có nhiều trang nội dung.
- Có nhiều tín hiệu nhu cầu.
- Xuất hiện trong nhiều lần quét.

Không nên tạo một doanh nghiệp mới chỉ vì Search Provider trả về một URL khác.

## 8.2. Page và Signal phải tách biệt

Một trang website không đồng nghĩa với một tín hiệu nhu cầu.

Ví dụ, một trang giới thiệu doanh nghiệp có thể không chứa tín hiệu đào tạo nào. Một trang tin tức khác có thể chứa nhiều tín hiệu khác nhau.

Do đó:

- Page lưu thông tin về nội dung nguồn.
- Signal lưu thông tin về nhu cầu được phát hiện từ nội dung đó.

## 8.3. Mọi Signal phải có Evidence

Một tín hiệu được hệ thống ghi nhận cần có:

- URL nguồn.
- Nội dung trích dẫn.
- Thời điểm thu thập.
- Thông tin doanh nghiệp liên quan.
- Kết quả phân loại.

Nếu không có bằng chứng đủ rõ, hệ thống cần đánh dấu tín hiệu ở mức chưa chắc chắn hoặc không ghi nhận là nhu cầu đã xác nhận.

## 8.4. Phân biệt điểm số và trạng thái nhu cầu

Hai thông tin này không thay thế cho nhau.

Ví dụ:

- Một tín hiệu có điểm 85 nhưng chỉ là tín hiệu gián tiếp.
- Một tín hiệu có điểm 65 nhưng thể hiện rõ doanh nghiệp đang tìm đơn vị đào tạo.

Điểm số dùng để sắp xếp ưu tiên; trạng thái nhu cầu dùng để diễn tả bản chất của tín hiệu.

## 8.5. Không ghi đè mất lịch sử

Khi doanh nghiệp có tín hiệu mới, hệ thống cần lưu được lịch sử phát hiện.

Không nên cập nhật một tín hiệu cũ thành tín hiệu mới nếu hai thông tin phản ánh hai sự kiện khác nhau.

# 9. Công nghệ và thành phần dự kiến

| Thành phần | Công nghệ / phương án | Ghi chú |
|---|---|---|
| Ngôn ngữ phát triển | Python | Tận dụng codebase hiện có |
| Company Discovery | Serper API | Đã chốt cho MVP; dùng adapter để có thể thay provider |
| Website Crawling | Python crawler | Tận dụng và điều chỉnh module hiện có |
| Content Processing | Python | Làm sạch và chuẩn hóa nội dung |
| Rule-based Detection | Python Rules Engine | Xây dựng baseline |
| AI Classification | AI API | Thử nghiệm theo hướng Hybrid |
| Database | Supabase | Project riêng cho Sellbird |
| Scheduling | GitHub Actions | Manual và scheduled run |
| Version Control | GitHub | Quản lý code và workflow |

Đây là danh sách công nghệ định hướng cho MVP, không phải quyết định khóa cứng mọi thư viện và nhà cung cấp.

Các lựa chọn cụ thể cần được kiểm tra về chi phí, giới hạn sử dụng, khả năng tích hợp và độ ổn định. Việc sử dụng dịch vụ trả phí cần được tổng hợp thành phương án chi phí để trình người có thẩm quyền quyết định.

# 10. Những gì nằm ngoài kiến trúc MVP

Để tránh mở rộng phạm vi không cần thiết, các thành phần sau chưa nằm trong pipeline MVP:

- Facebook và LinkedIn collectors.
- Social listening.
- Telegram notification.
- Dashboard.
- CRM integration.
- Email outreach.
- MCP Server.
- Contact enrichment.

Các thành phần này không được tự ý đưa vào pipeline chính khi chưa có quyết định mở rộng phạm vi.

# 11. Những nội dung cần team review

Trước khi khóa T02, team cần xác nhận:

| Nội dung | Người xác nhận | Kết quả cần có |
|---|---|---|
| Search Provider và cách tìm doanh nghiệp | Dũng | Phương án khả thi và giới hạn sử dụng |
| Cách xác minh website | Dũng + Phước | Quy tắc nhận diện website chính thức |
| Giới hạn crawl | Phước | Số trang/domain, timeout, rate limit |
| Quy tắc làm sạch nội dung | Phước | Input/output thống nhất |
| Classification input/output | Hải + Phước | Data contract giữa crawler và classifier |
| Taxonomy và topic mapping | Tuyển | Định nghĩa nghiệp vụ được thống nhất theo T03, T04 |
| AI Classification | Hải | Phương án thử nghiệm Hybrid |
| Scoring | Tuyển + Hải | Quy tắc và cách đánh giá theo T05 |
| Database | Dũng | Schema và quan hệ dữ liệu |
| Pipeline orchestration | Phước | Luồng chạy, retry và checkpoint |

Các giới hạn kỹ thuật có thể bắt đầu bằng giá trị đề xuất từ Owner, sau đó điều chỉnh khi thử nghiệm. Không cần chờ mọi thông số hoàn hảo mới bắt đầu xây dựng.

# 12. Tiêu chí hoàn thành T02

T02 được xem là hoàn thành khi:

- [ ] Cả team hiểu được kiến trúc tổng thể của Sellbird.
- [ ] Các module và trách nhiệm của từng module được xác định.
- [ ] Luồng dữ liệu từ Discovery đến Storage được thống nhất.
- [ ] Đầu vào và đầu ra của các module quan trọng được mô tả.
- [ ] Phân biệt rõ Company, Website Page và Training Signal.
- [ ] Quy tắc lưu bằng chứng được thống nhất.
- [ ] Có nguyên tắc xử lý lỗi, retry và chạy lại.
- [ ] Các thành viên xác nhận phạm vi công việc của mình.
- [ ] Những nội dung kỹ thuật còn mở được chuyển thành task triển khai cụ thể.

---

# 13. TEAM CHECKLIST – HOÀN THIỆN TÀI LIỆU T02

## 13.1. Hướng dẫn sử dụng

**Đây là checklist để cả team phối hợp hoàn thiện chính tài liệu T02 này.**

Quy định cập nhật:

- Mọi người trực tiếp đọc, review và bổ sung nội dung vào chính tài liệu T02 này.
- Không tạo tài liệu mới, không tạo bản T02 riêng, không đổi tên file.
- Khi hoàn thành một công việc, chỉ tick `[x]` khi thực sự hoàn thành.
- Nếu phát hiện nội dung chưa chính xác hoặc chưa đầy đủ, hãy chỉnh sửa và bổ sung trực tiếp vào đúng mục trong tài liệu.
- Nếu có vấn đề chưa thống nhất, ghi chú ngay tại mục liên quan và đánh dấu `[!]`.
- Không tự ý thay đổi các quyết định đã được thống nhất trong T01.
- Các đề xuất thay đổi về nghiệp vụ cần được Tuyển xác nhận trước khi đưa vào tài liệu chính thức.

Quy ước trạng thái:

- `[ ]` Chưa thực hiện.
- `[x]` Đã hoàn thành.
- `[!]` Đang vướng mắc / cần team thống nhất.

## 13.2. Dũng – Discovery & Data Infrastructure

- [x] Review luồng Company Discovery trong kiến trúc.
- [x] Xác nhận phương án Search Provider có thể sử dụng.
- [x] Xác nhận cách tìm kiếm và xác minh website doanh nghiệp Việt Nam.
- [x] Review yêu cầu dữ liệu đầu ra của Company Discovery.
- [x] Đề xuất cấu trúc dữ liệu doanh nghiệp cần lưu trong Supabase.
- [x] Review phương án lưu trữ và quản lý dữ liệu.
- [x] Liệt kê những điểm chưa rõ hoặc chưa khả thi về hạ tầng.
- [x] Bổ sung các nội dung cần thiết trực tiếp vào tài liệu T02.

**Các điểm `[!]` Dũng đã ghi nhận trong T02 và đang chờ team chốt trước khi sign-off:**
1. `[x]` **(Mục 3.1)** Xác nhận với Tuyển về việc cấp `SERPER_API_KEY` (hoặc Search Provider thay thế) và hạn mức quota cho giai đoạn chạy thử MVP.
2. `[x]` **(Mục 3.7)** Xác nhận với Tuyển về thông tin Supabase project riêng cho Sellbird (`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`).
3. `[x]` **(Mục 3.7 & 5.2)** Nhờ Phước review thiết kế bảng `website_pages` và `scan_run_companies` phục vụ `CheckpointStore` trước khi chạy migration. *(Phước đã review & xác nhận khớp; bổ sung `pending`/`running` và `processing_status`/`detection_version`.)*

## 13.3. Phước – Crawler & Pipeline Engineering

- [x] Review luồng Website Verification và Website Crawling.
- [x] Xác nhận khả năng tái sử dụng các module crawler hiện có trong Sellbird.
- [x] Đề xuất cách tìm và ưu tiên các trang có thông tin về đào tạo.
- [x] Review luồng Content Processing.
- [x] Xác định dữ liệu đầu vào và đầu ra giữa các bước xử lý.
- [x] Review phương án Pipeline Orchestration.
- [x] Đề xuất cách xử lý lỗi, retry và checkpoint.
- [x] Liệt kê những điểm chưa rõ hoặc chưa khả thi về kỹ thuật.
- [x] Bổ sung các nội dung cần thiết trực tiếp vào tài liệu T02.

**Các điểm `[!]` Phước đã ghi nhận trong T02 và đang chờ team chốt trước khi sign-off:**
1. `[x]` **(Mục 3.3)** Xử lý website SPA/JavaScript-rendered trong MVP (đề xuất dùng HTTP tĩnh + gắn cờ `js_rendered_skipped`).
2. `[x]` **(Mục 3.3)** Xử lý file PDF/DOCX đính kèm như thông báo mời thầu/RFP (đề xuất MVP chưa parse PDF, chỉ lưu URL).
3. `[x]` **(Mục 3.4)** Phước đã triển khai `ContentChunk`, offsets, cờ phần chưa xử lý và `AttachmentMeta`; Hải xác nhận baseline `4000` ký tự/chunk × `10` chunks/trang để chạy thử. Giới hạn token theo model và trạng thái Detection trong Supabase còn theo dõi ở các mục `[!]` riêng.
4. `[x]` **(Mục 5.2)** Đã review và chốt cấu trúc `scan_run_companies` + `website_pages` với Dũng; đã nâng cấp `CheckpointStore` hỗ trợ `pending`/`running`, resume và reprocessing theo `content_hash` + `detection_version`.

## 13.4. Hải – AI Detection & Data Quality

- [x] Review luồng Demand Detection.
- [x] Kiểm tra khả năng chuyển Business Taxonomy thành các nhãn phân loại kỹ thuật.
- [x] Đề xuất đầu vào và đầu ra của Classification Module.
- [x] Làm rõ phần nào sử dụng Rule-based, phần nào sử dụng AI.
- [x] Đề xuất cách trích xuất và xác thực Evidence.
- [x] Review cách đánh giá chất lượng kết quả phân loại.
- [x] Liệt kê những điểm chưa rõ hoặc chưa khả thi về mặt phân loại dữ liệu.
- [x] Bổ sung các nội dung cần thiết trực tiếp vào tài liệu T02.

**Phạm vi review:** Đã bổ sung thiết kế Demand Detection tại mục 3.4, 3.5 và 5.2. Checklist ghi nhận phần review tài liệu; việc triển khai classifier và sign-off T02 được nghiệm thu riêng.

**Các điểm `[!]` Hải ghi nhận trong T02 và đang chờ team chốt trước khi sign-off:**

1. `[x]` **(Mục 3.4 – Hải)** Xác nhận baseline `4000` ký tự × `10` chunks, offsets và quy tắc không suy diễn phần chưa xử lý; `[!]` giới hạn token/API cần model đã duyệt.
2. `[x]` **(Mục 3.5 – Hải)** Bổ sung contract JSON, enum T03, `processing_status` tách `demand_status`, quy tắc chunk/evidence và ca nghiệm thu tích hợp.
3. `[x]` **(Mục 3.5 – Hải)** Đã tích hợp validator, tổng hợp v2 và giữ chunk reviews/errors trong pipeline. `[!]` Phước/Dũng review contract/store và kiểm chứng Supabase thực.
4. `[x]` **(Mục 3.5 – Hải)** Đề xuất thang confidence, phương pháp hiệu chuẩn và ngưỡng chạy thử. `[!]` Còn thu thập/gán nhãn tập mẫu, chạy đánh giá thực tế; Tuyển chốt threshold và tiêu chí nghiệm thu sau báo cáo.
5. `[x]` **(Mục 3.3, 3.5 – Tuyển)** Đã chốt HTML tĩnh, bỏ qua JavaScript rendering, PDF/DOCX chỉ lưu URL và metadata.
6. `[x]` **(Mục 5.2 – Hải)** Đã sửa bỏ qua Detection lỗi/partial, hỗ trợ chạy lại theo key/phiên bản/layout và tái sử dụng chunk tốt. `[!]` Dũng/Phước xác nhận checkpoint bền vững và upsert thực.

## 13.5. Tuyển – Product/Business Owner (PIC)

- [x] Xây dựng bản nền T02, mô tả mục đích và kiến trúc tổng quan Sellbird.
- [x] Xây dựng luồng dữ liệu từ Company Discovery đến Data Storage.
- [x] Xác định các module chính và trách nhiệm dự kiến của từng module.
- [x] Đối chiếu phạm vi kiến trúc với định hướng và giới hạn MVP trong T01.
- [x] Xác định nguyên tắc phân biệt Company, Website Page và Training Signal.
- [x] Đưa ra nguyên tắc lưu trữ Evidence và truy xuất nguồn gốc tín hiệu.
- [x] Đề xuất nguyên tắc Hybrid giữa Rule-based và AI Classification.
- [x] Xác định phạm vi các thành phần nằm ngoài MVP.
- [x] Xây dựng checklist review riêng cho Dũng, Phước và Hải.
- [x] Xác định quy trình review, bổ sung, tổng hợp và sign-off T02.
- [ ] Review và phản hồi các ý kiến chuyên môn của Dũng, Phước và Hải.
- [ ] Kiểm tra các đề xuất kỹ thuật có làm thay đổi phạm vi đã thống nhất trong T01 không.
- [ ] Tổng hợp các vấn đề team đưa ra.
- [ ] Chốt những quyết định nghiệp vụ còn mở.
- [ ] Kiểm tra sự thống nhất giữa T02 với T03, T04 và T05 sau khi các tài liệu này được hoàn thiện.
- [ ] Hoàn thiện T02 V1.0 sau khi các thành viên đã review và bổ sung.
- [ ] Xác nhận tài liệu đáp ứng tiêu chí hoàn thành T02.

**Lưu ý:** Các checkbox ở nhóm A ghi nhận phần Tuyển đã thực hiện trong giai đoạn chuẩn bị tài liệu. Chúng không có nghĩa là toàn bộ kiến trúc đã được team phê duyệt. Các công việc ở nhóm B chỉ được tick khi hoàn thành thực tế.

## 13.6. Quy trình hoàn thiện và chốt T02

| Giai đoạn | Người phụ trách | Kết quả cần có |
|---|---|---|
| 1. Review chuyên môn | Dũng, Phước, Hải | Ý kiến và đề xuất chỉnh sửa |
| 2. Bổ sung nội dung | Từng Owner | Các phần kiến trúc được xác nhận |
| 3. Xử lý vấn đề còn mở | Cả team, Tuyển điều phối | Các quyết định được thống nhất |
| 4. Hoàn thiện tài liệu | Tuyển | T02 V1.0 hoàn chỉnh |
| 5. Xác nhận | Cả 4 thành viên | Team sign-off |

## 13.7. Điều kiện hoàn thành T02

T02 được xem là hoàn thành khi:

- [ ] Kiến trúc tổng thể được cả team thống nhất.
- [ ] Trách nhiệm và phạm vi của từng module được xác định rõ.
- [ ] Luồng dữ liệu giữa các module được thống nhất.
- [ ] Đầu vào và đầu ra của các module quan trọng được xác định.
- [ ] Phương án lưu trữ dữ liệu và vận hành được thống nhất ở mức thiết kế.
- [ ] Các vấn đề kỹ thuật quan trọng đã được giải quyết hoặc ghi nhận rõ hướng xử lý.
- [ ] Các quyết định nghiệp vụ phù hợp với T01.
- [ ] Tuyển xác nhận bản T02 hoàn chỉnh.
- [ ] Cả 4 thành viên xác nhận đã review tài liệu.

**Lưu ý:** Hoàn thành T02 không đồng nghĩa với việc đã code xong hệ thống. Đây là mốc hoàn thiện tài liệu thiết kế kiến trúc và thống nhất cách team sẽ triển khai MVP ở các giai đoạn tiếp theo.

---

# 14. TEAM CONFIRMATION

| Thành viên | Vai trò | Xác nhận |
|---|---|---|
| Dũng | Discovery & Data Infrastructure | [ ] |
| Phước | Crawler & Pipeline Engineering | [ ] |
| Hải | AI Detection & Data Quality | [ ] |
| Tuyển | Product/Business Owner – PIC | [ ] |

---

**Tài liệu phụ trách:** Tuyển – Product/Business Owner  
**Phiên bản:** V1.0  
**Trạng thái:** Tuyển đã hoàn thiện bản nền – Chờ Dũng, Phước, Hải review và bổ sung.
