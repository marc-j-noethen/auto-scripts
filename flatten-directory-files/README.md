# Flatten Directory Files

Move files from nested subdirectories into a single root directory.

## What It Does

This utility scans a target directory, finds all files stored in subfolders, and moves them into the root of the selected directory.

If duplicate file names exist, it automatically creates safe renamed versions like:

```text
report.pdf
report_1.pdf
report_2.pdf
```

## Features

- recursive file collection
- safe conflict handling
- dry-run mode
- optional empty-directory cleanup
- summary output at the end

## File

- `flatten_directory_files.py`

## Usage

### Preview changes without moving anything

```powershell
python flatten_directory_files.py "C:\path\to\folder" --dry-run
```

### Move files for real

```powershell
python flatten_directory_files.py "C:\path\to\folder"
```

### Move files and remove empty subdirectories

```powershell
python flatten_directory_files.py "C:\path\to\folder" --delete-empty-directories
```

### Full safe check before real run

```powershell
python flatten_directory_files.py "C:\path\to\folder" --dry-run --delete-empty-directories
```

## Good GitHub Use Case

This project is useful for showcasing:

- Python file automation
- safe bulk file handling
- command-line tooling
- practical scripting for daily operations
