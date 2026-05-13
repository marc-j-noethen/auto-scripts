from __future__ import annotations

import argparse
import re
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer


SUPPORTED_SUFFIXES = {".md", ".docx"}
WINDOWS_FONTS = [
    Path(r"C:\Windows\Fonts\arial.ttf"),
    Path(r"C:\Windows\Fonts\segoeui.ttf"),
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert Markdown and DOCX files into PDF files.",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="One or more files or directories to convert.",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default="output-pdfs",
        help="Directory where generated PDF files will be written.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Recursively scan directories for supported files.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite output files if they already exist.",
    )
    return parser


def register_font() -> str:
    # Prefer a Windows UI font when possible so exported PDFs keep a familiar,
    # readable office-style appearance without extra user configuration.
    for font_path in WINDOWS_FONTS:
        if font_path.exists():
            font_name = f"CustomFont-{font_path.stem}"
            pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
            return font_name
    return "Helvetica"


FONT_NAME = register_font()
BASE_STYLES = getSampleStyleSheet()


def build_styles() -> dict[str, ParagraphStyle]:
    styles: dict[str, ParagraphStyle] = {}
    styles["body"] = ParagraphStyle(
        "Body",
        parent=BASE_STYLES["BodyText"],
        fontName=FONT_NAME,
        fontSize=10.5,
        leading=14,
        spaceAfter=6,
        alignment=TA_LEFT,
    )
    styles["h1"] = ParagraphStyle(
        "H1",
        parent=styles["body"],
        fontSize=18,
        leading=22,
        spaceBefore=6,
        spaceAfter=10,
        textColor=HexColor("#102A43"),
    )
    styles["h2"] = ParagraphStyle(
        "H2",
        parent=styles["body"],
        fontSize=14,
        leading=18,
        spaceBefore=6,
        spaceAfter=8,
        textColor=HexColor("#1F3A5F"),
    )
    styles["h3"] = ParagraphStyle(
        "H3",
        parent=styles["body"],
        fontSize=12,
        leading=16,
        spaceBefore=4,
        spaceAfter=6,
        textColor=HexColor("#304D6D"),
    )
    styles["quote"] = ParagraphStyle(
        "Quote",
        parent=styles["body"],
        leftIndent=12,
        textColor=HexColor("#4F5D75"),
        italic=True,
    )
    styles["table"] = ParagraphStyle(
        "Table",
        parent=styles["body"],
        fontName=FONT_NAME,
        fontSize=9,
        leading=11,
        leftIndent=4,
    )
    return styles


PDF_STYLES = build_styles()


def sanitize_text(text: str) -> str:
    # ReportLab is much happier with normalized punctuation than with mixed
    # smart quotes and symbols copied from Word or web pages.
    replacements = {
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
        "\u2714": "[x]",
        "\u2705": "[x]",
        "\u274c": "[x]",
        "\u26a0": "!",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def format_inline_markdown(text: str) -> str:
    text = sanitize_text(text)
    text = escape(text)
    text = re.sub(r"`([^`]+)`", rf'<font name="{FONT_NAME}">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    return text


def markdown_to_story(content: str) -> list:
    story: list = []
    in_code = False
    code_lines: list[str] = []

    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code:
                # Keep fenced code blocks preformatted so indentation and line
                # breaks survive the conversion intact.
                story.append(
                    Preformatted(
                        "\n".join(code_lines),
                        ParagraphStyle(
                            "CodeBlock",
                            parent=PDF_STYLES["body"],
                            fontName=FONT_NAME,
                            fontSize=9,
                            leading=11,
                            leftIndent=8,
                        ),
                    )
                )
                story.append(Spacer(1, 4))
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_lines.append(sanitize_text(line))
            continue

        if not stripped:
            story.append(Spacer(1, 6))
            continue

        if stripped.startswith("|"):
            if re.fullmatch(r"\|?[\s:-|]+\|?", stripped):
                continue
            # We intentionally keep table handling simple: preserve each row's
            # readable text without trying to fully rebuild HTML-like tables.
            story.append(Paragraph(format_inline_markdown(stripped), PDF_STYLES["table"]))
            continue

        if stripped.startswith("# "):
            story.append(Paragraph(format_inline_markdown(stripped[2:]), PDF_STYLES["h1"]))
            continue

        if stripped.startswith("## "):
            story.append(Paragraph(format_inline_markdown(stripped[3:]), PDF_STYLES["h2"]))
            continue

        if stripped.startswith("### "):
            story.append(Paragraph(format_inline_markdown(stripped[4:]), PDF_STYLES["h3"]))
            continue

        if stripped.startswith(">"):
            story.append(Paragraph(format_inline_markdown(stripped.lstrip(">").strip()), PDF_STYLES["quote"]))
            continue

        bullet_match = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        ordered_match = re.match(r"^(\s*)\d+\.\s+(.*)$", line)

        if bullet_match:
            # Convert nested Markdown indentation into a visual left offset so
            # deeper list items still read like a hierarchy in the PDF.
            indent = len(bullet_match.group(1)) * 4
            style = ParagraphStyle(
                f"Bullet-{indent}",
                parent=PDF_STYLES["body"],
                leftIndent=12 + indent,
                firstLineIndent=0,
            )
            story.append(Paragraph(format_inline_markdown(bullet_match.group(2)), style, bulletText="-"))
            continue

        if ordered_match:
            indent = len(ordered_match.group(1)) * 4
            style = ParagraphStyle(
                f"Ordered-{indent}",
                parent=PDF_STYLES["body"],
                leftIndent=12 + indent,
                firstLineIndent=0,
            )
            story.append(Paragraph(format_inline_markdown(ordered_match.group(2)), style))
            continue

        story.append(Paragraph(format_inline_markdown(stripped), PDF_STYLES["body"]))

    if in_code and code_lines:
        story.append(
            Preformatted(
                "\n".join(code_lines),
                ParagraphStyle(
                    "CodeBlockFinal",
                    parent=PDF_STYLES["body"],
                    fontName=FONT_NAME,
                    fontSize=9,
                    leading=11,
                    leftIndent=8,
                ),
            )
        )

    return story


def docx_to_story(source: Path) -> list:
    story: list = []
    document = Document(str(source))

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            story.append(Spacer(1, 6))
            continue

        style_name = paragraph.style.name.lower() if paragraph.style and paragraph.style.name else ""
        # Only the most useful heading levels get special styling. Everything
        # else falls back to body text to keep the output predictable.
        if "heading 1" in style_name:
            story.append(Paragraph(format_inline_markdown(text), PDF_STYLES["h1"]))
        elif "heading 2" in style_name:
            story.append(Paragraph(format_inline_markdown(text), PDF_STYLES["h2"]))
        elif "heading" in style_name:
            story.append(Paragraph(format_inline_markdown(text), PDF_STYLES["h3"]))
        else:
            story.append(Paragraph(format_inline_markdown(text), PDF_STYLES["body"]))

    return story


def collect_input_files(raw_inputs: list[str], recursive: bool) -> list[Path]:
    files: list[Path] = []
    seen: set[Path] = set()

    for raw_input in raw_inputs:
        path = Path(raw_input).expanduser().resolve()

        if not path.exists():
            print(f"Skipping missing path: {path}")
            continue

        if path.is_file():
            if path.suffix.lower() in SUPPORTED_SUFFIXES and path not in seen:
                files.append(path)
                seen.add(path)
            continue

        pattern = "**/*" if recursive else "*"
        for candidate in sorted(path.glob(pattern)):
            if candidate.is_file() and candidate.suffix.lower() in SUPPORTED_SUFFIXES:
                resolved = candidate.resolve()
                # The set prevents duplicate work when the user passes nested
                # folders or overlapping paths on the command line.
                if resolved not in seen:
                    files.append(resolved)
                    seen.add(resolved)

    return files


def next_available_output_path(output_path: Path) -> Path:
    if not output_path.exists():
        return output_path

    counter = 1
    while True:
        # Avoid overwriting an existing PDF unless the user explicitly asked
        # for it with --overwrite.
        candidate = output_path.with_name(f"{output_path.stem}_{counter}{output_path.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def convert_file(source: Path, output_dir: Path, overwrite: bool) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{source.stem}.pdf"
    if output_path.exists() and not overwrite:
        output_path = next_available_output_path(output_path)

    if source.suffix.lower() == ".md":
        story = markdown_to_story(source.read_text(encoding="utf-8"))
    elif source.suffix.lower() == ".docx":
        story = docx_to_story(source)
    else:
        raise ValueError(f"Unsupported file type: {source}")

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        # Explicit margins keep the result readable both on screen and when
        # printed to paper.
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=source.stem,
    )
    document.build(story)
    return output_path


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    input_files = collect_input_files(args.inputs, recursive=args.recursive)
    if not input_files:
        print("No supported Markdown or DOCX files were found.")
        return 1

    output_dir = Path(args.output_dir).expanduser().resolve()
    created_files: list[Path] = []

    for source in input_files:
        try:
            output_path = convert_file(source, output_dir, overwrite=args.overwrite)
            created_files.append(output_path)
            print(f"Converted: {source} -> {output_path}")
        except Exception as exc:
            # Continue with the remaining files so one bad document does not
            # block the whole batch conversion run.
            print(f"Failed to convert {source}: {exc}")

    print()
    print("Summary")
    print("-------")
    print(f"Input files found: {len(input_files)}")
    print(f"PDF files created: {len(created_files)}")
    print(f"Output directory:  {output_dir}")
    return 0 if created_files else 1


if __name__ == "__main__":
    raise SystemExit(main())
