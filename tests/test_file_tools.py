"""Tests for file processing, math, and image tools."""

from __future__ import annotations

import csv
import io
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from claude_agent.tools.calculate import calculate as _calc_tool
from claude_agent.tools.describe_image import describe_image as _img_tool
from claude_agent.tools.download_file import download_file as _dl_tool
from claude_agent.tools.read_document import read_document as _doc_tool
from claude_agent.tools.read_pdf import read_pdf as _pdf_tool, _parse_pages, _format_table
from claude_agent.tools.read_spreadsheet import read_spreadsheet as _sheet_tool

calculate = _calc_tool.handler
describe_image = _img_tool.handler
download_file = _dl_tool.handler
read_document = _doc_tool.handler
read_pdf = _pdf_tool.handler
read_spreadsheet = _sheet_tool.handler


# --- read_pdf helpers ---


class TestParsePages:
    def test_single(self):
        assert _parse_pages("3", 10) == [2]

    def test_range(self):
        assert _parse_pages("1-3", 10) == [0, 1, 2]

    def test_comma_separated(self):
        assert _parse_pages("1,3,5", 10) == [0, 2, 4]

    def test_mixed(self):
        assert _parse_pages("1-2,5", 10) == [0, 1, 4]

    def test_clamp_to_total(self):
        assert _parse_pages("1-100", 5) == [0, 1, 2, 3, 4]

    def test_out_of_range_single(self):
        assert _parse_pages("20", 5) == []


class TestFormatTable:
    def test_basic(self):
        table = [["Name", "Age"], ["Alice", "30"], ["Bob", "25"]]
        md = _format_table(table)
        assert "| Name | Age |" in md
        assert "| --- | --- |" in md
        assert "| Alice | 30 |" in md

    def test_empty(self):
        assert _format_table([]) == ""

    def test_none_cells(self):
        table = [["A", None], [None, "B"]]
        md = _format_table(table)
        assert "| A |  |" in md


# --- read_spreadsheet ---


@pytest.mark.asyncio
class TestReadSpreadsheet:
    async def test_csv(self, tmp_path):
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("name,age\nAlice,30\nBob,25\n")

        result = await read_spreadsheet({"file_path": str(csv_file)})
        text = result["content"][0]["text"]
        assert "2 rows x 2 columns" in text
        assert "Alice" in text
        assert "Bob" in text

    async def test_tsv(self, tmp_path):
        tsv_file = tmp_path / "test.tsv"
        tsv_file.write_text("name\tage\nAlice\t30\n")

        result = await read_spreadsheet({"file_path": str(tsv_file)})
        assert "isError" not in result
        assert "Alice" in result["content"][0]["text"]

    async def test_max_rows(self, tmp_path):
        csv_file = tmp_path / "big.csv"
        lines = ["x\n"] + [f"{i}\n" for i in range(200)]
        csv_file.write_text("".join(lines))

        result = await read_spreadsheet({"file_path": str(csv_file), "max_rows": 5})
        text = result["content"][0]["text"]
        assert "showing first 5" in text

    async def test_unsupported_format(self, tmp_path):
        bad = tmp_path / "test.xyz"
        bad.write_text("nope")
        result = await read_spreadsheet({"file_path": str(bad)})
        assert result["isError"] is True


# --- read_document ---


@pytest.mark.asyncio
class TestReadDocument:
    async def test_docx(self, tmp_path):
        from docx import Document

        doc = Document()
        doc.add_paragraph("Hello world")
        doc.add_paragraph("Second paragraph")
        path = tmp_path / "test.docx"
        doc.save(str(path))

        result = await read_document({"file_path": str(path)})
        text = result["content"][0]["text"]
        assert "Hello world" in text
        assert "Second paragraph" in text

    async def test_pptx(self, tmp_path):
        from pptx import Presentation

        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
        from pptx.util import Inches

        txBox = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1))
        txBox.text_frame.paragraphs[0].text = "Slide content"
        path = tmp_path / "test.pptx"
        prs.save(str(path))

        result = await read_document({"file_path": str(path)})
        text = result["content"][0]["text"]
        assert "Slide 1" in text
        assert "Slide content" in text

    async def test_unsupported(self, tmp_path):
        bad = tmp_path / "test.txt"
        bad.write_text("nope")
        result = await read_document({"file_path": str(bad)})
        assert result["isError"] is True


# --- calculate ---


@pytest.mark.asyncio
class TestCalculate:
    async def test_arithmetic(self):
        result = await calculate({"expression": "2 + 3"})
        text = result["content"][0]["text"]
        assert "5" in text

    async def test_sqrt(self):
        result = await calculate({"expression": "sqrt(16)"})
        text = result["content"][0]["text"]
        assert "4" in text

    async def test_factorial(self):
        result = await calculate({"expression": "factorial(10)"})
        text = result["content"][0]["text"]
        assert "3628800" in text

    async def test_symbolic(self):
        result = await calculate({"expression": "simplify((x+1)**2 - x**2 - 2*x)"})
        text = result["content"][0]["text"]
        assert "1" in text

    async def test_invalid(self):
        result = await calculate({"expression": "???!!!@@@"})
        assert result["isError"] is True


# --- describe_image ---


@pytest.mark.asyncio
class TestDescribeImage:
    async def test_png(self, tmp_path):
        from PIL import Image

        img = Image.new("RGB", (100, 100), color="red")
        path = tmp_path / "test.png"
        img.save(str(path))

        result = await describe_image({"file_path": str(path)})
        assert len(result["content"]) == 2
        assert result["content"][0]["type"] == "image"
        assert result["content"][0]["mimeType"] == "image/png"
        assert result["content"][1]["type"] == "text"

    async def test_with_question(self, tmp_path):
        from PIL import Image

        img = Image.new("RGB", (50, 50), color="blue")
        path = tmp_path / "test.jpg"
        img.save(str(path), format="JPEG")

        result = await describe_image({
            "file_path": str(path),
            "question": "What color is this?",
        })
        assert result["content"][1]["text"] == "What color is this?"

    async def test_resize_large(self, tmp_path):
        from PIL import Image

        img = Image.new("RGB", (3000, 2000), color="green")
        path = tmp_path / "big.png"
        img.save(str(path))

        result = await describe_image({"file_path": str(path)})
        assert "isError" not in result

    async def test_missing_file(self):
        result = await describe_image({"file_path": "/nonexistent/img.png"})
        assert result["isError"] is True


# --- download_file ---


@pytest.mark.asyncio
class TestDownloadFile:
    @patch("claude_agent.tools.download_file.get_httpx")
    async def test_success(self, mock_get_httpx):
        mock_response = MagicMock()
        mock_response.headers = {"content-disposition": 'attachment; filename="test.txt"'}
        mock_response.content = b"hello world"
        mock_response.raise_for_status = MagicMock()

        mock_client = MagicMock()
        mock_client.get.return_value = mock_response
        mock_get_httpx.return_value = mock_client

        result = await download_file({"url": "https://example.com/test.txt"})
        text = result["content"][0]["text"]
        assert "Downloaded to:" in text
        assert "test" in text and ".txt" in text

    @patch("claude_agent.tools.download_file.get_httpx")
    async def test_error(self, mock_get_httpx):
        mock_client = MagicMock()
        mock_client.get.side_effect = RuntimeError("Connection failed")
        mock_get_httpx.return_value = mock_client

        result = await download_file({"url": "https://example.com/fail"})
        assert result["isError"] is True
