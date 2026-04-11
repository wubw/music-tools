"""Command-line interface for vocal separation."""

import argparse
import sys
from pathlib import Path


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
