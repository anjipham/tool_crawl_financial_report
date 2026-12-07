# bctc_crawl — mô-đun tải BCTC/BCTN

Tải báo cáo tài chính (BCTC) và báo cáo thường niên (BCTN) dạng PDF của doanh nghiệp niêm yết Việt Nam, tổ chức theo mã chứng khoán và kỳ báo cáo. Nguồn dữ liệu: API tài liệu của Vietstock (`finance.vietstock.vn/data/getdocument`) — gọi thẳng API nên không cần Selenium/trình duyệt.

## Cài đặt

```bash
pip install -r requirements.txt
```

## Dùng bằng dòng lệnh

```bash
# Liệt kê tài liệu của một mã/kỳ
python -m bctc_crawl list --ticker VCB --period 2026-Q3

# Tải BCTC hợp nhất quý 3/2026 về ./data/VCB/VCB_2026-Q3_hopnhat.pdf
python -m bctc_crawl download --ticker VCB --period 2026-Q3 --out ./data

# Tải mọi bản của kỳ (hợp nhất + công ty mẹ), hoặc BCTN năm
python -m bctc_crawl download --ticker FPT --period 2025 --kind all --out ./data
python -m bctc_crawl download --ticker FPT --period 2025 --type bctn --out ./data
```

Kỳ hợp lệ: `YYYY` (năm), `YYYY-Qn` (quý), `YYYY-H1` (6 tháng đầu năm).

## Dùng bằng mã Python

```python
from bctc_crawl import download_bctc, list_documents

path = download_bctc("VCB", "2026-Q3", "./data")          # -> Path tới PDF
docs = list_documents("FPT", "2025", doc_type="bctn")     # danh sách tài liệu
```

## Cấu trúc đầu ra

```
data/
  VCB/
    VCB_2026-Q3_hopnhat.pdf
    VCB_2025_hopnhat.pdf
  FPT/
    FPT_2025_hopnhat.pdf
```

File đã tải và hợp lệ (kiểm tra magic bytes `%PDF-`) sẽ không tải lại. Lỗi mạng được thử lại tối đa 3 lần.

## Kiểm thử

```bash
pip install -r requirements-dev.txt
pytest
```

## Ghi chú nguồn dữ liệu

- Vietstock là nguồn PDF chính; liên kết file nằm trên `static2.vietstock.vn`.
- vnstock cung cấp dữ liệu số liệu tài chính dạng bảng, không cung cấp file PDF BCTC, nên mô-đun này không phụ thuộc vnstock.
- Mã cũ (`vietstock.py`, `vietstockv2.py`, `vietstockv3.py`, `download.py`) là bản Selenium thời Colab, được giữ trong thư mục `legacy/` để tham khảo.
