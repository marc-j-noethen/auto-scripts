from __future__ import annotations

import argparse
import fnmatch
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export an ASCII directory tree to a text file.",
    )
    parser.add_argument(
        "source_directory",
        help="Directory to scan.",
    )
    parser.add_argument(
        "output_file",
        help="Text file that will receive the ASCII tree.",
    )
    parser.add_argument(
        "--directories-only",
        action="store_true",
        help="Only include directories in the output.",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=None,
        help="Maximum depth to include. Omit for full depth.",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Glob pattern to exclude. Can be passed multiple times.",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Include hidden files and folders.",
    )
    return parser


def is_hidden(path: Path) -> bool:
    return path.name.startswith(".")


def should_exclude(path: Path, patterns: list[str], include_hidden: bool) -> bool:
    if not include_hidden and is_hidden(path):
        return True

    # Support both simple patterns like "*.log" and broader path matches like
    # ".git" or "__pycache__" for practical project exports.
    return any(
        fnmatch.fnmatch(path.name, pattern) or fnmatch.fnmatch(str(path), pattern)
        for pattern in patterns
    )


def get_children(
    directory: Path,
    directories_only: bool,
    patterns: list[str],
    include_hidden: bool,
) -> list[Path]:
    children = []
    # Show directories before files so the exported tree is easier to scan.
    for path in sorted(directory.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower())):
        if should_exclude(path, patterns, include_hidden):
            continue
        if directories_only and not path.is_dir():
            continue
        children.append(path)
    return children


def write_tree(
    directory: Path,
    handle,
    directories_only: bool,
    patterns: list[str],
    include_hidden: bool,
    max_depth: int | None,
    depth: int = 0,
    prefix: str = "",
) -> None:
    if max_depth is not None and depth >= max_depth:
        return

    children = get_children(directory, directories_only, patterns, include_hidden)
    for index, child in enumerate(children):
        is_last = index == len(children) - 1
        connector = "`-- " if is_last else "|-- "
        handle.write(f"{prefix}{connector}{child.name}\n")

        if child.is_dir():
            # Extend the branch prefix so nested levels keep their visual tree
            # structure in plain text output.
            next_prefix = prefix + ("    " if is_last else "|   ")
            write_tree(
                child,
                handle,
                directories_only=directories_only,
                patterns=patterns,
                include_hidden=include_hidden,
                max_depth=max_depth,
                depth=depth + 1,
                prefix=next_prefix,
            )


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    source_directory = Path(args.source_directory).expanduser().resolve()
    output_file = Path(args.output_file).expanduser().resolve()

    if not source_directory.exists():
        print(f"Directory does not exist: {source_directory}")
        return 1

    if not source_directory.is_dir():
        print(f"Source must be a directory: {source_directory}")
        return 1

    # Create the parent path automatically so the export can be written to a
    # brand-new reporting folder without extra setup.
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", encoding="utf-8") as handle:
        handle.write(f"{source_directory}\n")
        write_tree(
            source_directory,
            handle,
            directories_only=args.directories_only,
            patterns=args.exclude,
            include_hidden=args.include_hidden,
            max_depth=args.max_depth,
        )

    print(f"Directory tree exported to: {output_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
