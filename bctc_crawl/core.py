"""Lõi bctc_crawl: chọn tài liệu đúng kỳ, tải PDF, đệm và kiểm tra."""
from __future__ import annotations

import logging
import re
from pathlib import Path

from .period import Period
from .vietstock import Document, VietstockSource

logger = logging.getLogger(__name__)

KIND_ORDER = {"hopnhat": 0, "congtyme": 1, "khac": 2}


def build_filename(ticker: str, period: Period, kind: str, doc_type: str = "bctc") -> str:
    return f"{ticker.strip().upper()}_{period.label}_{kind}.pdf"


def is_valid_pdf(path: Path) -> bool:
    try:
        if path.stat().st_size <= 0:
            return False
        with path.open("rb") as f:
            return f.read(5) == b"%PDF-"
    except OSError:
        return False


def list_documents(ticker: str, period: str | Period | None = None,
                   doc_type: str = "bctc", source: VietstockSource | None = None) -> list[Document]:
    src = source or VietstockSource()
    p = Period.parse(period) if isinstance(period, str) else period
    docs = src.list_documents(ticker, doc_type=doc_type, year=p.year if p else None)
    docs = [d for d in docs if d.url and d.file_ext.lower().startswith(".pdf")]
    if p:
        docs = [d for d in docs if p.matches_title(d.title)]
    return docs


def download_bctc(ticker: str, period: str | Period, out_dir: str | Path,
                  doc_type: str = "bctc", kind: str = "hopnhat",
                  source: VietstockSource | None = None) -> Path:
    """Tải BCTC/BCTN của `ticker` kỳ `period` vào `out_dir/<MÃ>/`.

    kind: 'hopnhat' (mặc định, dự phòng 'congtyme'), 'congtyme', hoặc 'all'
    (tải mọi bản của kỳ, trả về bản hợp nhất nếu có).
    Trả về đường dẫn file chính. File đã có và hợp lệ thì bỏ qua tải lại.
    """
    ticker = ticker.strip().upper()
    p = Period.parse(period) if isinstance(period, str) else period
    src = source or VietstockSource()
    docs = list_documents(ticker, p, doc_type=doc_type, source=src)
    if not docs:
        raise LookupError(f"Không tìm thấy {doc_type.upper()} {ticker} kỳ {p.label}")
    docs.sort(key=lambda d: KIND_ORDER.get(d.kind, 9))

    dest_dir = Path(out_dir) / ticker
    dest_dir.mkdir(parents=True, exist_ok=True)

    if kind == "all":
        chosen = docs
    else:
        chosen = [d for d in docs if d.kind == kind] or docs[:1]

    primary: Path | None = None
    for doc in chosen:
        dest = dest_dir / build_filename(ticker, p, doc.kind, doc_type)
        if is_valid_pdf(dest):
            logger.info("Đã có sẵn, bỏ qua: %s", dest)
        else:
            logger.info("Tải %s <- %s", dest.name, doc.url)
            content = src.download_file(doc.url)
            dest.write_bytes(content)
            if not is_valid_pdf(dest):
                dest.unlink(missing_ok=True)
                raise RuntimeError(f"File tải về không phải PDF hợp lệ: {doc.url}")
            logger.info("Đã tải %s (%d bytes)", dest, dest.stat().st_size)
        if primary is None:
            primary = dest
    assert primary is not None
    return primary
