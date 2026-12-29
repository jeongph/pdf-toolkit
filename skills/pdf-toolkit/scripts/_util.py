"""공통 유틸: 페이지 인자 파싱, 출력 경로 결정, 안전 저장."""

from __future__ import annotations

import os
import sys

import fitz


def parse_range(part: str, n: int) -> tuple[int, int]:
    """'5', '5-10', '15-', '15-end'를 (시작, 끝)으로 바꾼다. 1~n을 벗어나면 끝낸다."""
    def number(text: str) -> int:
        text = text.strip()
        if not (text.isascii() and text.isdigit()):  # int()는 '1_0'도 받는다
            raise ValueError(text)
        return int(text)

    start, sep, end = part.partition("-")
    try:
        a = number(start)
        if not sep:
            b = a
        else:
            b = n if end.strip().lower() in ("", "end") else number(end)
    except ValueError:
        sys.exit(f"invalid page '{part}'. expected like 5, 5-10, or 15-end")
    if not 1 <= a <= b <= n:
        sys.exit(f"invalid page '{part}'. this PDF has pages 1-{n}")
    return a, b


def parse_pages(spec: str, n: int) -> list[int]:
    """1-based 페이지 인자 파싱.

    예: 'all', '1,3,5', '5-10', '15-' (15부터 끝까지), '1,3,5-10'
    """
    s = spec.strip()
    if s.lower() == "all":
        return list(range(1, n + 1))
    pages = set()
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        a, b = parse_range(part, n)
        pages.update(range(a, b + 1))
    return sorted(pages)


def resolve_output(input_path: str, out_arg: str | None, in_place: bool, suffix: str = ".modified") -> str:
    if out_arg:
        return out_arg
    if in_place:
        return input_path
    base, ext = os.path.splitext(input_path)
    return f"{base}{suffix}{ext}"


def check_output(output_path: str, input_paths: list[str], in_place: bool = False, force: bool = False) -> None:
    """원본이나 이미 있는 파일을 모르고 덮어쓰지 않게 막는다."""
    if not os.path.exists(output_path):
        return
    if any(os.path.samefile(output_path, p) for p in input_paths):
        if not in_place:
            sys.exit(f"output is the same file as the input: {output_path}. choose another path with -o")
    elif not force:
        sys.exit(f"output already exists: {output_path}. choose another path, or pass --force to overwrite it")


def safe_save(doc, input_path: str, output_path: str, garbage: int = 0) -> None:
    """입력과 출력이 같으면 incremental save, 아니면 일반 save. 암호화 설정은 원본대로 둔다."""
    if os.path.exists(output_path) and os.path.samefile(input_path, output_path):
        if not doc.can_save_incrementally():
            sys.exit(f"cannot modify in place (the PDF is damaged or was repaired): {input_path}. use -o instead")
        doc.saveIncr()
    else:
        doc.save(output_path, garbage=garbage, encryption=fitz.PDF_ENCRYPT_KEEP)


def require_pdf(path: str) -> None:
    if not os.path.exists(path):
        sys.exit(f"PDF not found: {path}")
    if not path.lower().endswith(".pdf"):
        print(f"warning: {path} does not end with .pdf", file=sys.stderr)


def keep_pages(doc, pages: list[int]) -> None:
    """0-based 페이지만 남긴다. garbage를 켜고 저장하면 뺀 페이지의 내용은 파일에 남지 않는다."""
    # 접근성 태그와 여는 위치는 뺀 페이지를 계속 가리켜, 그대로 두면 그 내용까지 저장된다
    for key in ("StructTreeRoot", "OpenAction"):
        doc.xref_set_key(doc.pdf_catalog(), key, "null")
    doc.select(pages)


def open_pdf(path: str):
    try:
        doc = fitz.open(path)
    except fitz.FileDataError as e:
        sys.exit(f"cannot open PDF: {path} ({e})")
    if doc.needs_pass:
        sys.exit(f"PDF is password-protected: {path}")
    return doc
