"""CLI: python -m bctc_crawl download|list --ticker VCB --period 2026-Q3 --out ./data"""
from __future__ import annotations

import argparse
import logging
import sys

from .core import download_bctc, list_documents


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="bctc_crawl", description="Tải BCTC/BCTN doanh nghiệp niêm yết Việt Nam")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("download", "list"):
        sp = sub.add_parser(name)
        sp.add_argument("--ticker", required=True, help="Mã chứng khoán, ví dụ VCB")
        sp.add_argument("--period", help="Kỳ: YYYY, YYYY-Qn hoặc YYYY-H1")
        sp.add_argument("--type", dest="doc_type", default="bctc", choices=["bctc", "bctn"])
        if name == "download":
            sp.add_argument("--out", default="./data", help="Thư mục gốc đầu ra")
            sp.add_argument("--kind", default="hopnhat", choices=["hopnhat", "congtyme", "all"])
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        if args.cmd == "list":
            for d in list_documents(args.ticker, args.period, doc_type=args.doc_type):
                print(f"[{d.kind}] {d.title} -> {d.url}")
        else:
            if not args.period:
                ap.error("download cần --period")
            path = download_bctc(args.ticker, args.period, args.out,
                                 doc_type=args.doc_type, kind=args.kind)
            print(path)
    except Exception as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
