#!/usr/bin/env python3
"""지정 페이지를 새 PDF로 추출."""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _util import check_output, keep_pages, open_pdf, parse_pages, require_pdf, safe_save  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="PDF 페이지 추출")
    ap.add_argument("pdf")
    ap.add_argument("pages", help="추출할 페이지 (예: 1-50, 100-200)")
    ap.add_argument("-o", "--out")
    ap.add_argument("--force", action="store_true", help="이미 있는 출력 파일을 덮어쓴다")
    args = ap.parse_args()

    require_pdf(args.pdf)
    out = args.out or f"{os.path.splitext(args.pdf)[0]}.extracted.pdf"
    check_output(out, [args.pdf], force=args.force)

    src = open_pdf(args.pdf)
    n = len(src)
    pages = parse_pages(args.pages, n)
    if not pages:
        sys.exit("no pages to extract")

    # 새 문서로 옮기면 암호화와 권한이 풀리므로, 필요한 페이지만 남겨 다른 이름으로 저장한다
    keep_pages(src, [p - 1 for p in pages])
    safe_save(src, args.pdf, out, garbage=2)
    src.close()

    print(f"extracted {len(pages)} pages from {n}-page PDF -> {out}")


if __name__ == "__main__":
    main()
