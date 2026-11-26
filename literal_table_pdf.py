"""Generate a printable PDF table from a small CSV export."""

import argparse
import csv
import io
from pathlib import Path

MAX_BYTES = 256 * 1024
MAX_ROWS = 1_000
MAX_COLUMNS = 12
LINE_WIDTH = 100
ROWS_PER_PAGE = 49
SEPARATOR = " | "


def csv_to_pdf(data: bytes) -> bytes:
    """Return PDF bytes, raising ValueError for unsupported input."""
    if len(data) > MAX_BYTES:
        raise ValueError("input exceeds 256 KiB")

    rows = _read_rows(data)
    widths = [max(map(len, column)) for column in zip(*rows)]
    if sum(widths) + len(SEPARATOR) * (len(widths) - 1) > LINE_WIDTH:
        raise ValueError("table exceeds 100 printed characters; remove or shorten columns")

    def format_row(row):
        return SEPARATOR.join(cell.ljust(width) for cell, width in zip(row, widths))

    header = format_row(rows[0])
    rule = "-+-".join("-" * width for width in widths)
    body = rows[1:]
    pages = [
        [header, rule, *(format_row(row) for row in body[start:start + ROWS_PER_PAGE])]
        for start in range(0, max(len(body), 1), ROWS_PER_PAGE)
    ]
    return _write_pdf(pages)


def _read_rows(data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("input must be UTF-8") from exc

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    rows = []
    try:
        for index, row in enumerate(reader, 1):
            if index > MAX_ROWS + 1:
                raise ValueError("input exceeds 1,000 data rows")
            if index == 1 and (
                not 1 <= len(row) <= MAX_COLUMNS or any(not cell.strip() for cell in row)
            ):
                raise ValueError("header must contain 1 to 12 nonempty column names")
            if index > 1 and len(row) != len(rows[0]):
                raise ValueError(f"record {index} has the wrong number of columns")
            if any(not 32 <= ord(char) <= 126 for cell in row for char in cell):
                raise ValueError(f"record {index} contains non-printable or non-ASCII text")
            rows.append(row)
    except csv.Error as exc:
        raise ValueError(f"invalid or oversized CSV field near line {reader.line_num}") from exc

    if not rows:
        raise ValueError("input is empty; provide a CSV header")
    return rows


def _write_pdf(pages):
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    page_refs = []
    for number, lines in enumerate(pages, 1):
        page_id = len(objects) + 1
        page_refs.append(f"{page_id} 0 R")
        objects.append((
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {page_id + 1} 0 R >>"
        ).encode("ascii"))
        commands = ["BT /F1 9 Tf 12 TL 36 750 Td"]
        for line in [f"Page {number} of {len(pages)}", "", *lines]:
            # Hex strings enclose data without exposing PDF delimiters to cell text.
            commands.append(f"<{line.encode('ascii').hex()}> Tj T*")
        commands.append("ET")
        stream = "\n".join(commands).encode("ascii")
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
                       + stream + b"\nendstream")
    objects[1] = (
        f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(page_refs)}] >>"
    ).encode("ascii")

    pdf = bytearray(b"%PDF-1.7\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    startxref = len(pdf)
    size = len(objects) + 1
    pdf.extend(f"xref\n0 {size}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        pdf.extend(f"{offset:010} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Root 1 0 R /Size {size} >>\nstartxref\n{startxref}\n%%EOF\n"
               .encode("ascii"))
    return bytes(pdf)


def main():
    parser = argparse.ArgumentParser(description="Print a CSV as a literal-text PDF table.")
    parser.add_argument("input", type=Path, help="input CSV path")
    parser.add_argument("output", type=Path, help="new PDF path")
    args = parser.parse_args()
    try:
        with args.input.open("rb") as source:
            pdf = csv_to_pdf(source.read(MAX_BYTES + 1))
        with args.output.open("xb") as destination:
            destination.write(pdf)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
