"""Nguồn Vietstock: API tài liệu tại finance.vietstock.vn/data/getdocument.

Trang tài liệu nạp danh sách bằng AJAX; module này gọi thẳng API đó
(kèm mã chống giả mạo lấy từ trang) nên không cần Selenium/trình duyệt.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BASE = "https://finance.vietstock.vn"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
}

DOC_TYPES = {"bctc": 1, "bctn": 2}  # 1=Báo cáo tài chính, 2=Báo cáo thường niên


@dataclass
class Document:
    title: str
    url: str
    file_ext: str
    total_row: int = 0

    @property
    def kind(self) -> str:
        t = self.title.lower()
        if "hợp nhất" in t:
            return "hopnhat"
        if "công ty mẹ" in t:
            return "congtyme"
        return "khac"


class VietstockSource:
    def __init__(self, session: requests.Session | None = None, retries: int = 3):
        self.session = session or requests.Session()
        self.session.headers.update(HEADERS)
        self.retries = retries
        self._token: str | None = None

    def _request(self, method: str, url: str, **kw) -> requests.Response:
        last: Exception | None = None
        for attempt in range(1, self.retries + 1):
            try:
                r = self.session.request(method, url, timeout=30, **kw)
                r.raise_for_status()
                return r
            except requests.RequestException as e:
                last = e
                logger.warning("Lỗi mạng %s %s (lần %d/%d): %s", method, url, attempt, self.retries, e)
                if attempt < self.retries:
                    time.sleep(2 ** attempt)
        raise RuntimeError(f"Không gọi được {url}: {last}")

    def _fetch_token(self, ticker: str) -> str:
        page = f"{BASE}/{ticker}/tai-tai-lieu.htm?doctype=1"
        r = self._request("GET", page)
        soup = BeautifulSoup(r.text, "html.parser")
        inp = soup.find("input", {"name": "__RequestVerificationToken"})
        if not inp or not inp.get("value"):
            raise RuntimeError("Không lấy được mã chống giả mạo từ trang Vietstock")
        self._token = inp["value"]
        return self._token

    def list_documents(self, ticker: str, doc_type: str = "bctc",
                       year: int | None = None, max_pages: int = 20) -> list[Document]:
        ticker = ticker.strip().upper()
        if doc_type not in DOC_TYPES:
            raise ValueError(f"doc_type phải là một trong {list(DOC_TYPES)}")
        token = self._token or self._fetch_token(ticker)
        docs: list[Document] = []
        page = 1
        while page <= max_pages:
            data = {"code": ticker, "page": page, "type": DOC_TYPES[doc_type],
                    "__RequestVerificationToken": token}
            if year:
                data["year"] = year
            r = self._request("POST", f"{BASE}/data/getdocument", data=data,
                              headers={"Referer": f"{BASE}/{ticker}/tai-tai-lieu.htm?doctype=1",
                                       "X-Requested-With": "XMLHttpRequest"})
            try:
                rows = r.json()
            except ValueError:
                # Token hết hạn -> lấy lại một lần
                if page == 1:
                    token = self._fetch_token(ticker)
                    continue
                raise RuntimeError("Vietstock trả về không phải JSON")
            if not rows:
                break
            total = rows[0].get("TotalRow", 0)
            for row in rows:
                docs.append(Document(title=(row.get("Title") or "").strip(),
                                     url=(row.get("Url") or "").strip(),
                                     file_ext=(row.get("FileExt") or "").strip(),
                                     total_row=total))
            if len(docs) >= total:
                break
            page += 1
        logger.info("%s %s: %d tài liệu", ticker, doc_type, len(docs))
        return docs

    def download_file(self, url: str) -> bytes:
        return self._request("GET", url).content
