# Document to PDF Converter

Convert Markdown and DOCX files into PDF files from the command line.

## What It Does

This utility scans one or more files or directories and converts supported input files into PDF documents.

Supported input types:

- `.md`
- `.docx`

## Features

- command-line interface
- supports multiple files and directories
- optional recursive directory scan
- automatic output directory creation
- safe output naming when files already exist
- simple Markdown formatting support

## File

- `document_to_pdf_converter.py`

## Requirements

Install dependencies with:

```powershell
pip install -r requirements.txt
```

## Usage

### Convert a single file

```powershell
python document_to_pdf_converter.py "C:\path\to\notes.md"
```

### Convert multiple files into a custom output folder

```powershell
python document_to_pdf_converter.py notes.md report.docx --output-dir converted-pdfs
```

### Convert all supported files inside a folder recursively

```powershell
python document_to_pdf_converter.py "C:\path\to\documents" --recursive
```

### Overwrite existing PDFs

```powershell
python document_to_pdf_converter.py "C:\path\to\documents" --recursive --overwrite
```

## Output

By default, PDF files are written into:

```text
output-pdfs
```

## Good GitHub Use Case

This project works well as a small automation utility repository for:

- office automation
- learning Python CLI tooling
- showcasing file processing skills
- portfolio documentation
