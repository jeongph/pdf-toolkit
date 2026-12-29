#!/usr/bin/env python3
"""PDF를 페이지 범위별로 여러 파일로 분할."""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _util import check_output, keep_pages, open_pdf, parse_range, require_pdf, safe_save  # noqa: E402


def parse_ranges(spec: str, n: int) -> list[tuple[int, int]]:
    """예: '1-100,101-200,201-end' -> [(1,100), (101,200), (201,n)]"""
    return [parse_range(part.strip(), n) for part in spec.split(",")]


def main():
    ap = argparse.ArgumentParser(description="PDF 분할")
    ap.add_argument("pdf")
    ap.add_argument("ranges", help="페이지 범위 (예: '1-100,101-200,201-end')")
    ap.add_argument("--out-prefix", help="출력 파일명 프리픽스 (기본: 입력 파일명)")
    ap.add_argument("--force", action="store_true", help="이미 있는 출력 파일을 덮어쓴다")
    args = ap.parse_args()

    require_pdf(args.pdf)
    src = open_pdf(args.pdf)
    n = len(src)
    src.close()
    ranges = parse_ranges(args.ranges, n)
    base = args.out_prefix or os.path.splitext(args.pdf)[0]

    outs = [(f"{base}.part{i:02d}.pdf", a, b) for i, (a, b) in enumerate(ranges, 1)]
    for out_path, _, _ in outs:
        check_output(out_path, [args.pdf], force=args.force)

    for out_path, a, b in outs:
        # 새 문서로 옮기면 암호화와 권한이 풀리므로, 원본을 열어 필요한 페이지만 남긴다
        sub = open_pdf(args.pdf)
        keep_pages(sub, list(range(a - 1, b)))
        safe_save(sub, args.pdf, out_path, garbage=2)
        sub.close()

    print(f"split into {len(outs)} files:")
    for path, a, b in outs:
        print(f"  {path}: pages {a}-{b} ({b - a + 1}p)")


if __name__ == "__main__":
    main()
