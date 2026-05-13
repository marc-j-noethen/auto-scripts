from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Move all files from nested subdirectories into one root directory.",
    )
    parser.add_argument(
        "target_directory",
        help="Directory whose nested files should be moved into its root.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without moving any files.",
    )
    parser.add_argument(
        "--delete-empty-directories",
        action="store_true",
        help="Delete empty subdirectories after files have been moved.",
    )
    return parser


def collect_nested_files(root_directory: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root_directory.rglob("*")):
        # Files already in the root directory stay untouched. The script only
        # flattens content from deeper subfolders into that root.
        if path.is_file() and path.parent != root_directory:
            files.append(path)
    return files


def next_available_path(destination: Path) -> Path:
    if not destination.exists():
        return destination

    counter = 1
    while True:
        # If a name already exists in the root folder, add a numeric suffix
        # instead of silently overwriting the existing file.
        candidate = destination.with_name(f"{destination.stem}_{counter}{destination.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def move_files(root_directory: Path, dry_run: bool) -> tuple[int, list[str]]:
    moved_count = 0
    errors: list[str] = []

    for source_path in collect_nested_files(root_directory):
        destination_path = next_available_path(root_directory / source_path.name)
        relative_source = source_path.relative_to(root_directory)

        try:
            if dry_run:
                # Dry-run is essential for bulk file operations because users
                # can verify the plan before anything on disk changes.
                print(f"Would move: {relative_source} -> {destination_path.name}")
            else:
                shutil.move(str(source_path), str(destination_path))
                print(f"Moved:      {relative_source} -> {destination_path.name}")
            moved_count += 1
        except Exception as exc:
            message = f"{source_path}: {exc}"
            errors.append(message)
            print(f"ERROR: {message}")

    return moved_count, errors


def find_empty_directories(root_directory: Path) -> list[Path]:
    empty_directories: list[Path] = []
    for path in sorted(root_directory.rglob("*"), reverse=True):
        if path.is_dir() and path != root_directory:
            # Walk from the bottom up so nested empty folders are discovered
            # before their parents are evaluated.
            if not any(path.iterdir()):
                empty_directories.append(path)
    return empty_directories


def delete_empty_directories(root_directory: Path, dry_run: bool) -> int:
    empty_directories = find_empty_directories(root_directory)
    for directory in empty_directories:
        relative_path = directory.relative_to(root_directory)
        if dry_run:
            print(f"Would delete empty directory: {relative_path}")
        else:
            # Only confirmed-empty directories are removed. Non-empty folders
            # are left alone and reported afterwards.
            directory.rmdir()
            print(f"Deleted empty directory:    {relative_path}")
    return len(empty_directories)


def report_remaining_directories(root_directory: Path) -> list[Path]:
    remaining = [
        path
        for path in sorted(root_directory.rglob("*"))
        if path.is_dir() and path != root_directory and any(path.iterdir())
    ]

    if remaining:
        print()
        # This makes it easy to spot folders that still contain blocked files
        # or nested content after the flatten run.
        print("Remaining non-empty directories:")
        for directory in remaining:
            print(f"- {directory.relative_to(root_directory)}")
    return remaining


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    root_directory = Path(args.target_directory).expanduser().resolve()
    if not root_directory.exists():
        print(f"Directory does not exist: {root_directory}")
        return 1

    if not root_directory.is_dir():
        print(f"Target must be a directory: {root_directory}")
        return 1

    mode_label = "DRY RUN" if args.dry_run else "LIVE RUN"
    print(f"Mode: {mode_label}")
    print(f"Target directory: {root_directory}")
    print()

    moved_count, errors = move_files(root_directory, dry_run=args.dry_run)
    deleted_count = 0

    if args.delete_empty_directories:
        print()
        deleted_count = delete_empty_directories(root_directory, dry_run=args.dry_run)

    remaining_directories = report_remaining_directories(root_directory)

    print()
    print("Summary")
    print("-------")
    print(f"Files processed:            {moved_count}")
    print(f"Errors:                     {len(errors)}")
    print(f"Empty directories handled:  {deleted_count}")
    print(f"Remaining non-empty dirs:   {len(remaining_directories)}")
    # A non-zero exit code is useful when the script is used inside larger
    # automation workflows or scheduled tasks.
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
