from pathlib import Path

import pytest

from bctc_crawl.core import build_filename, download_bctc, is_valid_pdf
from bctc_crawl.period import Period
from bctc_crawl.vietstock import Document

PDF_BYTES = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


def test_build_filename():
    assert build_filename("vcb", Period.parse("2026-Q3"), "hopnhat") == "VCB_2026-Q3_hopnhat.pdf"
    assert build_filename("FPT", Period.parse("2025"), "congtyme") == "FPT_2025_congtyme.pdf"
    assert build_filename("VCB", Period.parse("2026-H1"), "hopnhat") == "VCB_2026-H1_hopnhat.pdf"


def test_period_parse_and_match():
    q3 = Period.parse("2026-Q3")
    assert q3.matches_title("BCTC Hợp nhất quý 3 năm 2026")
    assert not q3.matches_title("BCTC Hợp nhất quý 2 năm 2026")
    assert Period.parse("2026-Q2").matches_title("BCTC Công ty mẹ Soát xét 6 tháng đầu năm 2026")
    assert Period.parse("2025").matches_title("BCTC Hợp nhất năm 2025")
    assert not Period.parse("2025").matches_title("BCTC Hợp nhất quý 4 năm 2025")
    with pytest.raises(ValueError):
        Period.parse("Q3-2026")


def test_is_valid_pdf(tmp_path):
    good = tmp_path / "a.pdf"; good.write_bytes(PDF_BYTES)
    bad = tmp_path / "b.pdf"; bad.write_bytes(b"<html>not pdf</html>")
    empty = tmp_path / "c.pdf"; empty.write_bytes(b"")
    assert is_valid_pdf(good)
    assert not is_valid_pdf(bad)
    assert not is_valid_pdf(empty)
    assert not is_valid_pdf(tmp_path / "missing.pdf")


class FakeSource:
    def __init__(self):
        self.downloads = 0

    def list_documents(self, ticker, doc_type="bctc", year=None):
        return [
            Document("BCTC Công ty mẹ quý 3 năm 2026", "https://x/me.pdf", ".pdf"),
            Document("BCTC Hợp nhất quý 3 năm 2026", "https://x/hn.pdf", ".pdf"),
            Document("BCTC Hợp nhất quý 2 năm 2026", "https://x/q2.pdf", ".pdf"),
        ]

    def download_file(self, url):
        self.downloads += 1
        return PDF_BYTES


def test_download_prefers_consolidated_and_caches(tmp_path):
    src = FakeSource()
    out = download_bctc("VCB", "2026-Q3", tmp_path, source=src)
    assert out == tmp_path / "VCB" / "VCB_2026-Q3_hopnhat.pdf"
    assert is_valid_pdf(out)
    assert src.downloads == 1
    # Lần hai: file đã có -> không tải lại
    out2 = download_bctc("VCB", "2026-Q3", tmp_path, source=src)
    assert out2 == out
    assert src.downloads == 1


def test_download_missing_period_raises(tmp_path):
    with pytest.raises(LookupError):
        download_bctc("VCB", "2020-Q1", tmp_path, source=FakeSource())
