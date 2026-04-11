"""Command-line interface for vocal separation."""

import argparse
import sys
from pathlib import Path


def validate_input(input_path: Path) -> str | None:
    """Validate input file.

    Args:
        input_path: Path to input file

    Returns:
        Error message if invalid, None if valid
    """
    if not input_path.exists():
        return f"File not found: {input_path}"

    if input_path.suffix.lower() != ".mp3":
        return f"Not an MP3 file: {input_path} (expected .mp3 extension)"

    return None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Arguments to parse (defaults to sys.argv[1:])

    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        prog="separate-vocals",
        description="Separate vocals from instrumental audio in MP3 files",
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Input MP3 file",
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("."),
        help="Output directory (default: current directory)",
    )

    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--vocals-only",
        action="store_true",
        help="Only produce vocals file",
    )
    output_group.add_argument(
        "--instrumental-only",
        action="store_true",
        help="Only produce instrumental file",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show progress info",
    )

    return parser.parse_args(argv)
