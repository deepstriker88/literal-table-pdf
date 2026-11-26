# Literal Table PDF

Print a small CSV export as a PDF table while keeping IDs like `000007`
and text like `=1+1` exactly as written. It runs locally in one command.

## What it does

Turns the first CSV record into column headings, sizes columns to the data,
and repeats the headings on numbered US Letter pages.

## Quick start

Open a terminal in the extracted project directory and copy the script to a
working folder. These commands use a POSIX shell.

```sh
mkdir -p "$HOME/literal-table-pdf-demo"
cp literal_table_pdf.py "$HOME/literal-table-pdf-demo/"
cd "$HOME/literal-table-pdf-demo"
cat > inventory.csv <<'CSV'
ID,Note
000007,=1+1
001200,"Dock, west"
CSV
python3 literal_table_pdf.py inventory.csv inventory.pdf
```

Expected terminal output is `Wrote inventory.pdf`. Open the PDF and look for
`000007`, `=1+1`, and `Dock, west` in the table. On repeat runs, choose a
new PDF filename.

## Common examples

- Run `python3 literal_table_pdf.py nightly.csv nightly.pdf` after a CSV export.
- Run `python3 literal_table_pdf.py --help` to see the input and output arguments.

## API

Place `literal_table_pdf.py` beside your Python script.

```python
from literal_table_pdf import csv_to_pdf

pdf = csv_to_pdf(b"ID,Status\n000007,Ready\n")
print(pdf[:8].decode("ascii"))
```

This prints `%PDF-1.7`. The function accepts CSV bytes and returns PDF bytes.
It raises `ValueError` for invalid or unsupported input and performs no file I/O.
The command returns 0 on success and 1 on conversion or file errors.
Argument usage errors return 2.

## Requirements

Python 3.9 or later. The script uses only the Python standard library.
Use a PDF reader to view or print the result.

## Security and limitations

The command reads the input file you name and creates a new output file.
It does not upload CSV data or evaluate formulas. Cell text is encoded as
PDF text. The output is unencrypted, so handle it like the original CSV.

Input must be UTF-8 with an optional BOM. Use a comma delimiter, double
quotes around fields containing commas, and doubled quotes for a literal
quote inside a quoted field. The first row must have 1 to 12 nonempty
headings. Every data row must have the same number of fields.

The limit is 256 KiB, 1,000 data rows and 100 printed characters per table
line including column spacing. Use printable ASCII inside cells. Accents,
tabs and embedded line breaks are rejected. The layout adds alignment
spaces and divides long tables into pages. It uses fixed page dimensions
and has no wrapping, PDF tagging, charts, or styling controls.

## Troubleshooting

- **Wrong number of columns** — check for missing delimiters or quote a field
  containing a comma.
- **Table exceeds 100 printed characters** — remove unused columns or shorten
  values before exporting. The tool stops instead of clipping any column.
- **File exists** — choose a different output filename. The command preserves
  the existing file.
- **File write error** — check permissions and free space. An interrupted
  write can leave a partial output file. Retry with a new filename.

## Verification

Eight tests passed on Python 3.12.3, including the inventory example run
from an extracted source ZIP, a multi-page table, and output-file protection.
PDF structure and stored text were checked in tests. Display in an
independent PDF reader remains unverified.


## Installation and support

Extract the source archive, then use `py -3 literal_table_pdf.py inventory.csv inventory.pdf` on Windows or `python3 literal_table_pdf.py inventory.csv inventory.pdf` on Linux/macOS.

Use synthetic or redacted inputs in bug reports. Optional support: https://buymeacoffee.com/eztoolgo (no entitlement or subscription).

## Download and run

Use the versioned download ZIP attached to the corresponding release. Extract the complete archive and open index.html for the local interface and setup steps. No account or subscription is required.
