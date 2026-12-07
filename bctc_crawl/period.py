"""Phân tích kỳ báo cáo: '2026-Q3' (quý), '2026' (năm), '2026-H1' (6 tháng)."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Period:
    year: int
    quarter: int | None = None  # 1..4; None = báo cáo năm
    half: bool = False          # True = 6 tháng đầu năm (soát xét)

    @classmethod
    def parse(cls, text: str) -> "Period":
        t = text.strip().upper().replace(" ", "")
        m = re.fullmatch(r"(\d{4})-Q([1-4])", t)
        if m:
            return cls(int(m.group(1)), int(m.group(2)))
        m = re.fullmatch(r"(\d{4})-H1", t)
        if m:
            return cls(int(m.group(1)), 2, half=True)
        m = re.fullmatch(r"(\d{4})", t)
        if m:
            return cls(int(m.group(1)))
        raise ValueError(f"Kỳ không hợp lệ: {text!r} (dùng YYYY, YYYY-Qn hoặc YYYY-H1)")

    @property
    def label(self) -> str:
        if self.half:
            return f"{self.year}-H1"
        if self.quarter:
            return f"{self.year}-Q{self.quarter}"
        return f"{self.year}"

    def matches_title(self, title: str) -> bool:
        """Tiêu đề Vietstock dạng 'BCTC Hợp nhất quý 3 năm 2026',
        'BCTC Công ty mẹ Soát xét 6 tháng đầu năm 2026', 'BCTC ... năm 2025'."""
        t = title.lower()
        if str(self.year) not in t:
            return False
        if self.half:
            return "6 tháng" in t or "6t" in t or "bán niên" in t
        if self.quarter:
            if f"quý {self.quarter}" in t or f"q{self.quarter}" in t:
                return True
            # Quý 2 thường kèm bản soát xét 6 tháng — coi là cùng kỳ
            return self.quarter == 2 and "6 tháng" in t
        # Báo cáo năm: có 'năm YYYY' nhưng không phải quý/6 tháng
        return "quý" not in t and "6 tháng" not in t
