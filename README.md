# 🛡️ Dynamic Analysis JS Sandbox (Air-Gapped Telemetry Engine)

> **Môi trường lồng kính cách ly mạng tuyệt đối (True Air-Gapped) & Kích hoạt hành vi tự động (Interaction Graph Driver) dùng để phân tích động, đánh chặn I/O đa giao thức và bóc tách Endpoint cho các dự án Web/JS.**

---

## 🌟 Tính Năng Cốt Lõi (Key Features)

- **🔒 Cách ly Mạng Tuyệt đối (True Air-Gapped Network)**:
  - Sử dụng mạng Docker nội bộ (`internal: true`), chặn 100% kết nối ra ngoài Internet thực tế.
  - **Universal DNS Catch-All (`MAP * sinkhole`)**: Tự động bẻ lái mọi domain lạ, CDN, IP ngầm về máy chủ Sinkhole nội bộ mà không cần khai báo trước.

- **🤖 Trình Kích Hoạt Hành Vi Đồ Thị DOM (Dynamic State & Action Graph Driver)**:
  - Tự động quét và chuyển đổi trạng thái trên giao diện (`<select>`, radio, checkbox).
  - Tự động kích hoạt toàn bộ các Action Nodes (`<button>`, `<a>`, input sliders, map canvas).
  - **Chống Chu Trình Vòng Lặp (Cycle Detection via DOM Hash)**: Tự động băm mã trạng thái giao diện, cắt tỉa nhánh ngay lập tức khi phát hiện bẫy lặp giao diện ($A \to B \to A$).

- **⚡ Đánh Chặn Đa Giao Thức (Multi-Protocol Sinkhole)**:
  - Hỗ trợ **HTTP / HTTPS (SSL Interception), WebSocket, Raw TCP Socket, gRPC, GraphQL**.
  - **Mock Rule Engine**: Tự động trả về phản hồi giả lập hợp lệ (JS ESM, CSS, WASM, Parquet, Arrow stream, JSON) để duy trì vòng đời ứng dụng trong Sandbox.

- **🚀 Lưu Trữ Dạng Cột Tốc Độ Cao (PyArrow & Polars Parquet Engine)**:
  - Telemetry được ghi trực tiếp ra tệp columnar `audit_log.parquet` (Snappy compression).
  - Truy vấn, phân loại và thống kê hàng chục ngàn sự kiện I/O trong chưa đầy **0.05 giây** bằng **Polars**.
  - Tự động gắn nhãn **`is_whitelisted`** để lọc nhanh giữa các dịch vụ công cộng phổ biến (Google Maps, Fonts, GTM, Zalo SDK) và API nghiệp vụ/khả nghi.

- **🛡️ Thiết Kế An Toàn Chủ Động (Zero-Exploit Surface by Design)**:
  - **Bỏ qua hoàn toàn giao thức SOAP/XML (`bypass_soap: true`)** nhằm triệt tiêu bề mặt tấn công XXE (XML External Entity Injection), SOAP Action Spoofing và tránh làm phình rác tệp Parquet.

---

## 🏗️ Kiến Trúc Hệ Thống (Architecture Overview)

```
                    +------------------------------------------+
                    |           MÃ NGUỒN CẦN PHÂN TÍCH         |
                    |         (Mounted to /project:ro)         |
                    +------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| 📦 QUARANTINE_NET (Air-Gapped Docker Bridge, internal: true)                      |
|                                                                                   |
|  +-------------------------------------+   Universal DNS   +--------------------+ |
|  |       SANDBOX RUNNER CONTAINER      | =================>| SINKHOLE CONTAINER | |
|  | - Web Server nội bộ (Port 8080)     |  (MAP * sinkhole) | - Dual HTTP (80)   | |
|  | - Headless Chromium (Playwright)    |                   |   & HTTPS (443 TLS)| |
|  | - State & Action Graph Explorer     |                   | - WS & Raw TCP 9000| |
|  | - DOM Hash Cycle Detector           |                   | - SOAP Filter      | |
|  +-------------------------------------+                   | - Mock Rules Engine| |
|                                                            +--------------------+ |
|                                                                       |           |
+-----------------------------------------------------------------------|-----------+
                                                                        v
                                                            +-----------------------+
                                                            |   data/outputs/       |
                                                            |   audit_log.parquet   |
                                                            +-----------------------+
                                                                        |
                                                                        v
                                                            +-----------------------+
                                                            |   Polars Data Engine  |
                                                            |   (analyze_logs.py)   |
                                                            +-----------------------+
```

---

## 🚀 Hướng Dẫn Sử Dụng (Quick Start)

### 1. Chuẩn bị môi trường
Yêu cầu hệ thống đã cài đặt:
- **Docker** & **Docker Compose**
- **Python 3.10+** (để chạy script phân tích dữ liệu)

Cài đặt thư viện phân tích:
```bash
pip install polars pyarrow pyyaml
```

---

### 2. Nạp mã nguồn dự án cần phân tích
Đặt toàn bộ thư mục dự án Web/JS (hoặc file `.js` / HTML) vào đường dẫn:
```text
sandbox_project/data/target_project/
```
*(Hệ thống hỗ trợ cả Single JS, Backend Node.js, Frontend SPA hoặc các thư mục con lồng nhau).*

---

### 3. Tùy chỉnh cấu hình (`config.yaml`)
Mọi thông số vận hành của hệ thống đều được quản lý tập trung tại `config.yaml`:
```yaml
crawler:
  max_depth: null             # null = Không giới hạn độ sâu cây DOM
  max_total_actions: null     # null = Không giới hạn số lần click
  page_load_timeout_ms: 30000 # Thời gian chờ tải trang
  action_delay_secs: 1.0      # Độ trễ giữa mỗi hành động
  enable_cycle_detection: true# Chống chu trình lặp vô tận

sinkhole:
  parquet_flush_interval_secs: 2
  bypass_soap: true           # Bỏ qua SOAP/XML
  whitelist_domains:
    - "cdn.jsdelivr.net"
    - "fonts.googleapis.com"
    - "www.googletagmanager.com"
    - "sp.zalo.me"
```

---

### 4. Khởi chạy Sandbox
Chạy lệnh sau trong thư mục `sandbox_project/`:
```bash
# Khởi động cụm Sandbox phân tích
docker compose up --build -d

# Theo dõi tiến trình tương tác DOM của bot
docker compose logs -f sandbox_runner
```

---

### 5. Xuất báo cáo Telemetry với Polars
Sau khi bot phân tích xong, chạy script để xem bảng thống kê và danh sách Endpoint đã bóc tách:
```bash
python analyze_logs.py
```

**Mẫu kết quả trích xuất thực tế (Bóc tách đầy đủ 4 HuggingFace APIs & Telemetry):**
```text
=================================================================
 DYNAMIC TELEMETRY AUDIT REPORT: [audit_log_3.parquet]
=================================================================

[*] Tong so su kien I/O bat duoc: 21

--- [1] Thong ke theo Giao thuc (Protocol) ---
shape: (1, 3)
┌──────────┬──────────────┬─────────────┐
│ protocol ┆ total_events ┆ total_bytes │
│ ---      ┆ ---          ┆ ---         │
│ str      ┆ u32          ┆ i64         │
╞══════════╪══════════════╪═════════════╡
│ HTTPS    ┆ 21           ┆ 0           │
└──────────┴──────────────┴─────────────┘
-----------------------------------------------------------------

--- [2] Top Tên Miền / Endpoints Gọi Nhiều Nhất ---
shape: (3, 5)
┌──────────┬────────────────────────────────┬────────┬─────────────┬───────────────────────────────┐
│ protocol ┆ target_host                    ┆ method ┆ calls_count ┆ sample_path                   │
│ ---      ┆ ---                            ┆ ---    ┆ ---         ┆ ---                           │
│ str      ┆ str                            ┆ str    ┆ u32         ┆ str                           │
╞══════════╪════════════════════════════════╪════════╪═════════════╪═══════════════════════════════╡
│ HTTPS    ┆ cdn.jsdelivr.net               ┆ GET    ┆ 7           ┆ /npm/@finos/perspective-viewe │
│          ┆                                ┆        ┆             ┆ r…                            │
│ HTTPS    ┆ cong-anh-nguyen-dispatch-log-s ┆ GET    ┆ 7           ┆ /api/parquet/8865666249fffff  │
│          ┆ …                              ┆        ┆             ┆                               │
│ HTTPS    ┆ unpkg.com                      ┆ GET    ┆ 7           ┆ /vis-timeline@latest/styles/v │
│          ┆                                ┆        ┆             ┆ i…                            │
└──────────┴────────────────────────────────┴────────┴─────────────┴───────────────────────────────┘
-----------------------------------------------------------------

--- [3] Thong ke cac Request Error/Missing (0 events) ---
-----------------------------------------------------------------

--- [4] Chi Tiet Toan Bo 4 API HuggingFace & Dữ Liệu Nghiệp Vụ ---
shape: (15, 5)
┌──────────┬─────────────────────────────────┬─────────────────────────────────┬────────┬───────┐
│ protocol ┆ target_host                     ┆ path_or_channel                 ┆ method ┆ count │
│ ---      ┆ ---                             ┆ ---                             ┆ ---    ┆ ---   │
│ str      ┆ str                             ┆ str                             ┆ str    ┆ u32   │
╞══════════╪═════════════════════════════════╪═════════════════════════════════╪════════╪═══════╡
│ HTTPS    ┆ cong-anh-nguyen-dispatch-log-s… ┆ /api/dispatch_parquet/88656662… ┆ GET    ┆ 2     │
│ HTTPS    ┆ cong-anh-nguyen-dispatch-log-s… ┆ /api/arrow/8865666249fffff      ┆ GET    ┆ 2     │
│ HTTPS    ┆ cong-anh-nguyen-dispatch-log-s… ┆ /api/parquet/8865666249fffff    ┆ GET    ┆ 2     │
│ HTTPS    ┆ cong-anh-nguyen-dispatch-log-s… ┆ /api/dispatch_arrow/8865666249… ┆ GET    ┆ 1     │
│ HTTPS    ┆ unpkg.com                       ┆ /leaflet@1.9.4/dist/leaflet.cs… ┆ GET    ┆ 1     │
│ HTTPS    ┆ unpkg.com                       ┆ /deck.gl-leaflet@1.3.1/dist/de… ┆ GET    ┆ 1     │
│ HTTPS    ┆ unpkg.com                       ┆ /vis-timeline@latest/styles/vi… ┆ GET    ┆ 1     │
│ HTTPS    ┆ unpkg.com                       ┆ /h3-js@3.7.2                    ┆ GET    ┆ 1     │
│ HTTPS    ┆ unpkg.com                       ┆ /deck.gl@8.9.36/dist.min.js     ┆ GET    ┆ 1     │
│ HTTPS    ┆ cdn.jsdelivr.net                ┆ /npm/@finos/perspective-viewer… ┆ GET    ┆ 1     │
└──────────┴─────────────────────────────────┴─────────────────────────────────┴────────┴───────┘
```

---

## 📂 Cấu Trúc Thư Mục (Project Layout)

```text
sandbox_project/
├── config.yaml               # File cấu hình tập trung cho toàn hệ thống
├── docker-compose.yml        # Định nghĩa mạng cách ly và 2 container dịch vụ
├── analyze_logs.py           # Engine đọc và phân tích tệp Parquet bằng Polars
├── data/
│   ├── target_project/       # Nơi người dùng đặt mã nguồn cần phân tích (ro)
│   └── outputs/
│       └── audit_log.parquet # Dữ liệu telemetry I/O được ghi ra định dạng cột
├── sinkhole/                 # Phân hệ Đánh chặn đa giao thức & Mock Server
│   ├── Dockerfile
│   ├── main.py               # Uvicorn Dual-Port (80 & 443 TLS) + WS & TCP
│   ├── data_writer.py        # PyArrow Parquet Columnar Storage Engine
│   ├── rules/
│   │   └── mock_rules.py     # Bộ quy tắc phản hồi giả lập & Whitelist
│   └── plugins/
│       ├── http_interceptor.py
│       ├── ws_interceptor.py
│       └── tcp_interceptor.py
└── sandbox/                  # Phân hệ Giam cầm & Kích hoạt hành vi
    ├── Dockerfile
    ├── entrypoint.sh         # Auto-Detect Project Structure (SPA / Node.js)
    └── runner.py             # Playwright State & Action Graph Crawler
```

---

## ⚖️ Tuyên Bố Miễn Trừ Trách Nhiệm (Legal Disclaimer)

> **CẢNH BÁO QUAN TRỌNG:**
> 
> 1. Công cụ này được phát triển **hoàn toàn cho mục đích nghiên cứu bảo mật, phân tích động mã độc (Dynamic Malware Analysis), kiểm thử an toàn thông tin (Security Auditing) và trích xuất Endpoint phục vụ tối ưu hóa phần mềm**.
> 2. Người sử dụng công cụ phải hoàn toàn tự chịu trách nhiệm pháp lý đối với bất kỳ tệp mã nguồn hoặc dữ liệu nào được đưa vào phân tích trong môi trường này (**BYOC - Bring Your Own Code**).
> 3. Tác giả và những người đóng góp vào dự án **không chịu bất kỳ trách nhiệm pháp lý nào** đối với mọi hành vi lạm dụng công cụ nhằm mục đích xâm nhập trái phép, vi phạm bản quyền hoặc các hoạt động phi pháp khác.
