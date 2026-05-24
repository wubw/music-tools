"""Command-line interface for MP3 quality analysis."""

import argparse
import sys
from pathlib import Path

from analyze_mp3.analyzer import (
    analyze_mp3,
    analyze_batch,
    find_mp3_files,
    format_results,
    format_results_csv,
    write_results_csv,
)


def validate_input(input_path: Path) -> str | None:
    """Validate input file or directory.

    Args:
        input_path: Path to input file or directory

    Returns:
        Error message if invalid, None if valid
    """
    if not input_path.exists():
        return f"Path not found: {input_path}"

    if input_path.is_file() and input_path.suffix.lower() != ".mp3":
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
        prog="analyze-mp3",
        description="Analyze MP3 audio quality metrics",
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Input MP3 file or directory (directories are searched recursively)",
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="Output CSV file for batch results (required for directory input)",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON (single file only)",
    )

    parser.add_argument(
        "--detailed",
        action="store_true",
        help="Include spectral and pre-echo analysis",
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress progress output (batch mode)",
    )

    return parser.parse_args(argv)


def print_progress(current: int, total: int, file_path: Path) -> None:
    """Print progress for batch processing.

    Args:
        current: Current file number (1-indexed)
        total: Total number of files
        file_path: Path to current file
    """
    print(f"[{current}/{total}] Analyzing: {file_path.name}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """Main entry point.

    Args:
        argv: Command-line arguments

    Returns:
        Exit code (0=success, 1=input error, 2=processing error)
    """
    args = parse_args(argv)

    # Validate input
    error = validate_input(args.input)
    if error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    # Single file mode
    if args.input.is_file():
        try:
            results = analyze_mp3(args.input, detailed=args.detailed)
            output_format = "json" if args.json else "text"
            print(format_results(results, output_format))
        except Exception as e:
            print(f"Error during analysis: {e}", file=sys.stderr)
            return 2
        return 0

    # Directory mode
    if args.input.is_dir():
        # Find all MP3 files
        mp3_files = find_mp3_files(args.input)

        if not mp3_files:
            print(f"No MP3 files found in: {args.input}", file=sys.stderr)
            return 1

        # Determine output path
        if args.output:
            output_path = args.output
        else:
            # Default: create CSV in the input directory
            output_path = args.input / "quality_analysis.csv"

        if not args.quiet:
            print(f"Found {len(mp3_files)} MP3 file(s)", file=sys.stderr)
            print(f"Output: {output_path}", file=sys.stderr)
            print("", file=sys.stderr)

        # Progress callback
        progress_callback = None if args.quiet else print_progress

        # Analyze all files
        try:
            results_list = analyze_batch(
                mp3_files,
                detailed=args.detailed,
                progress_callback=progress_callback,
            )
        except Exception as e:
            print(f"Error during batch analysis: {e}", file=sys.stderr)
            return 2

        # Write CSV
        try:
            write_results_csv(results_list, output_path, detailed=args.detailed)
        except Exception as e:
            print(f"Error writing CSV: {e}", file=sys.stderr)
            return 2

        # Summary
        ok_count = sum(1 for r in results_list if r.get("status") == "ok")
        error_count = len(results_list) - ok_count

        if not args.quiet:
            print("", file=sys.stderr)
            print(f"Complete: {ok_count} succeeded, {error_count} failed", file=sys.stderr)
            print(f"Results saved to: {output_path}", file=sys.stderr)

        return 0 if error_count == 0 else 2

    return 1


if __name__ == "__main__":
    sys.exit(main())
