import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from literal_table_pdf import csv_to_pdf

ROOT = Path(__file__).resolve().parents[1]
HEADER = b"ID,Note\n"
DATA = b'000007,=1+1\n001200,"Dock, west"\n'


def printed_lines(pdf):
    return [bytes.fromhex(item.decode("ascii")).decode("ascii").rstrip()
            for item in re.findall(rb"<([0-9a-f]*)> Tj", pdf)]


class TableTests(unittest.TestCase):
    def test_literal_fields_and_quoted_comma(self):
        self.assertEqual(
            printed_lines(csv_to_pdf(HEADER + DATA)),
            ["Page 1 of 1", "", "ID     | Note", "-------+-----------",
             "000007 | =1+1", "001200 | Dock, west"],
        )

    def test_repeated_headings_and_complete_body(self):
        pdf = csv_to_pdf(HEADER + DATA * 25)
        lines = printed_lines(pdf)
        self.assertIn("Page 2 of 2", lines)
        self.assertEqual(lines.count("ID     | Note"), 2)
        body = [line for line in lines if line.startswith(("000007", "001200"))]
        self.assertEqual(body, ["000007 | =1+1", "001200 | Dock, west"] * 25)

    def test_input_is_encoded_as_text_and_output_is_deterministic(self):
        source = b"Text\n" + bytes(range(32, 127)).replace(b'"', b'""') + b"\n"
        source = b'Text\n"' + source[5:-1] + b'"\n'
        result = csv_to_pdf(source)
        self.assertEqual(result, csv_to_pdf(source))
        self.assertEqual(printed_lines(result)[-1], bytes(range(32, 127)).decode())
        self.assertNotIn(bytes(range(32, 127)), result)

    def test_bom_crlf_and_empty_body(self):
        lines = printed_lines(csv_to_pdf(b"\xef\xbb\xbfID,Note\r\n"))
        self.assertEqual(lines, ["Page 1 of 1", "", "ID | Note", "---+-----"])

    def test_maximum_row_count_and_width(self):
        source = b"ID\n" + (b"9" * 100 + b"\n") * 1000
        lines = printed_lines(csv_to_pdf(source))
        self.assertIn("Page 21 of 21", lines)
        self.assertEqual(lines.count("9" * 100), 1000)

    def test_invalid_inputs(self):
        cases = [
            (b"", "empty"), (b"\xff", "UTF-8"), (b",Note\n", "header"),
            (b"a," * 12 + b"b\n", "header"), (HEADER + b"1\n", "columns"),
            (HEADER + b'1,"open\n', "invalid"), (b"T\n\"a\nb\"\n", "ASCII"),
            (b"T\n" + "é\n".encode(), "ASCII"), (b"T\n" + b"x" * 101, "100 printed"),
            (b"T\n" + b"x\n" * 1001, "1,000"), (b"x" * 262145, "256 KiB"),
        ]
        for data, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                csv_to_pdf(data)

    def test_pdf_object_offsets_and_stream_lengths(self):
        pdf = csv_to_pdf(HEADER + DATA * 25)
        self.assertTrue(pdf.startswith(b"%PDF-1.7\n"))
        start = int(pdf.split(b"startxref\n")[-1].splitlines()[0])
        xref = pdf[start:].splitlines()
        self.assertEqual(xref[0], b"xref")
        count = int(xref[1].split()[1])
        self.assertEqual(count, 8)
        for number, entry in enumerate(xref[3:2 + count], 1):
            offset = int(entry[:10])
            self.assertTrue(pdf[offset:].startswith(f"{number} 0 obj\n".encode()))
        streams = re.findall(rb"/Length (\d+) >>\nstream\n(.*?)\nendstream", pdf, re.S)
        self.assertEqual(len(streams), 2)
        for length, stream in streams:
            self.assertEqual(int(length), len(stream))
        self.assertIn(b"/Count 2 /Kids [4 0 R 6 0 R]", pdf)

    def test_cli_from_extracted_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            archive = work / "source.zip"
            with zipfile.ZipFile(archive, "w") as release:
                for name in ("literal_table_pdf.py", "README.md", "LICENSE", "SECURITY.md", "CHANGELOG.md"):
                    release.write(ROOT / name, name)
            with zipfile.ZipFile(archive) as release:
                release.extractall(work / "installed")
            (work / "inventory.csv").write_bytes(HEADER + DATA)
            command = [sys.executable, "-B", "installed/literal_table_pdf.py",
                       "inventory.csv", "inventory.pdf"]
            result = subprocess.run(command, cwd=work, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "Wrote inventory.pdf\n")
            output = work / "inventory.pdf"
            original = output.read_bytes()
            self.assertEqual(original, csv_to_pdf(HEADER + DATA))
            result = subprocess.run(command, cwd=work, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(output.read_bytes(), original)
            (work / "inventory.csv").write_bytes(b"")
            command[-1] = "invalid.pdf"
            result = subprocess.run(command, cwd=work, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("empty", result.stderr)
            self.assertFalse((work / "invalid.pdf").exists())
