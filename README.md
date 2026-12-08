# STLab03 – Unit Testing & Assertions (EduParking)

Bài tập thực hành **STLab03 – Unit Testing & Assertions** môn **Software Testing** (Kiểm thử phần mềm) trên ứng dụng **EduParking**.

- **Sinh viên:** Lê Phan Thành Thiên Định
- **MSSV:** 23110074
- **Lớp:** 23TTH
- **GitHub Repository:** https://github.com/thiendinh1/STLab03

---

## 1. Tổng quan bài toán & Quy trình

EduParking quản lý bãi giữ xe trong bộ nhớ với 12 yêu cầu nghiệp vụ (`REQ-01` → `REQ-12`), gồm:
- **Phần A — Hàm thuần:** `is_valid_plate`, `parked_hours`, `parking_fee`, `occupancy_rate`
- **Phần B — Lớp có state (`ParkingLot`):** `can_enter`, `check_in`, `check_out` (quản lý `occupied`, `inside`, `debts`, `blacklist`, `revenue`)

Quy trình thực hiện tuân thủ 6 bước chuẩn:
1. Phân tích 12 Requirement & xác định expected độc lập.
2. Thiết kế bảng Test Data (Positive / Negative / Edge theo EP & BVA).
3. Tự động hóa **69 unit test** bằng `pytest` (AAA, 4 loại assertion, `setup_method`/`teardown_method`, **13 hàm `@pytest.mark.parametrize`** — 12 hàm ở `test_functions.py` và 1 hàm ở `test_parking_lot.py`, không dùng `mock`/`fixture`).
4. Xuất **Test Report v1** (`reports/v1`) trên `parking_app.py` nguyên bản — phát hiện **6 FAIL** tương ứng **4 defect thực tế**.
5. Viết **4 Defect Reports** (`DEF-01` → `DEF-04`) và sửa thành `parking_app.py` v2 (lưu bản gốc `parking_app_v1.py`).
6. Chạy **Regression** toàn bộ bộ test → xuất **Test Report v2** (`reports/v2`) đạt **69/69 PASS (100%)**, coverage **100% line / 100% branch**, và kiểm định chất lượng bằng **7 Mutant (7/7 killed)**.

---

## 2. Tóm tắt kết quả v1 vs v2

| Phiên bản | Executed | PASS | FAIL | BLOCKED | Pass Rate (%) | REQ Covered | Line Cov (%) | Branch Cov (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **EduParking v1** | 69 | 63 | 6 | 0 | 91.3% | 12/12 | 100.0% | 100.0% |
| **EduParking v2** | 69 | 69 | 0 | 0 | 100.0% | 12/12 | 100.0% | 100.0% |

### 4 Defect đã phát hiện và khắc phục

| Defect ID | REQ | Hàm | Nguyên nhân gốc rễ (v1) | Bản sửa (v2) |
| :--- | :--- | :--- | :--- | :--- |
| **DEF-01** | REQ-02 | `parked_hours` | Dùng `minutes // 60 + 1` khiến mốc chẵn 60, 120 phút bị cộng dư 1 giờ | `max(1, math.ceil(seconds / 3600))` |
| **DEF-02** | REQ-06 | `can_enter` | Dùng `<= DEBT_LIMIT`, cho phép nợ đúng 100.000đ vào bãi | Đổi thành `< DEBT_LIMIT` |
| **DEF-03** | REQ-09 | `check_in` | Tăng `self.occupied += 1` trước khi kiểm tra `ALREADY_INSIDE` | Tăng `occupied` sau kiểm tra `ALREADY_INSIDE` |
| **DEF-04** | REQ-12 | `check_out` | Cộng `self.revenue += fee` trước khi cộng `LOST_TICKET` (50.000đ) | Cộng `revenue` sau khi đã cộng phụ thu mất vé |

---

## 3. Cấu trúc thư mục

```text
STLab03/
├── README.md
├── requirements.txt
├── parking_app_v1.py                # Mã nguồn v1 nguyên bản (bằng chứng trước khi sửa)
├── parking_app.py                   # Mã nguồn v2 (đã khắc phục 4 defect)
├── test_functions.py                # 47 unit test cho REQ-01 → REQ-05 (12 hàm parametrize)
├── test_parking_lot.py              # 22 unit test cho REQ-06 → REQ-12 (1 hàm parametrize, kế thừa ParkingLotCase)
├── test_report.py                   # Script tự động xuất báo cáo (XML, CSV, XLSX, HTML, PNG)
├── reports/
│   ├── v1/                          # Báo cáo lần 1 (63 PASS / 6 FAIL)
│   └── v2/                          # Báo cáo lần 2 (69 PASS / 0 FAIL)
├── 23110074_LePhanThanhThienDinh_STLab03.ipynb # Notebook đã chạy đầy đủ từ đầu đến cuối
└── 23110074_LePhanThanhThienDinh_STLab03.pdf   # Báo cáo chi tiết 11 mục (Evidence, Defect, Problem Solving, Interview)
```

---

## 4. Hướng dẫn chạy từ môi trường sạch

```bash
# 1. Cài đặt thư viện cần thiết
pip install -r requirements.txt

# 2. Chạy toàn bộ 69 unit test kèm đo Line & Branch Coverage trên v2
pytest -v --cov=parking_app --cov-branch --cov-report=term-missing test_functions.py test_parking_lot.py
```

Hoặc mở `23110074_LePhanThanhThienDinh_STLab03.ipynb` trên Google Colab / Jupyter và chọn **Run All** để tái lập trọn vẹn quá trình từ `v1` → `reports/v1` → `v2` → `reports/v2` → Mutation Testing.
