# Directory Tree Exporter

Export a directory structure into a readable ASCII tree inside a text file.

## What It Does

This utility scans a directory and writes its structure to a text file using a simple tree format.

Example output:

```text
C:\Projects\example
|-- docs
|   `-- readme.md
|-- src
|   |-- app.py
|   `-- utils.py
`-- requirements.txt
```

## Features

- exports full directory trees
- optional directory-only mode
- optional maximum depth
- exclude patterns
- optional hidden-file support

## File

- `export_directory_tree.py`

## Usage

### Export a full tree

```powershell
python export_directory_tree.py "C:\path\to\project" "project-tree.txt"
```

### Export only directories

```powershell
python export_directory_tree.py "C:\path\to\project" "project-tree.txt" --directories-only
```

### Limit depth

```powershell
python export_directory_tree.py "C:\path\to\project" "project-tree.txt" --max-depth 2
```

### Exclude common folders

```powershell
python export_directory_tree.py "C:\path\to\project" "project-tree.txt" --exclude __pycache__ --exclude .git
```

## Good GitHub Use Case

This project is useful for showcasing:

- filesystem traversal
- clean command-line interface design
- export/report tooling
- practical scripting for documentation
