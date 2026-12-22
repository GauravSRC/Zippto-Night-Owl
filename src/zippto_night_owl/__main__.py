import argparse
from pathlib import Path

from .config import REQUIRED, data_path


def main():
    parser = argparse.ArgumentParser(description="Zippto Night Owl analysis")
    commands = parser.add_subparsers(dest="command", required=True)
    doctor = commands.add_parser(
        "doctor", help="Check required input files without writing anything"
    )
    doctor.add_argument("--data-dir", type=Path, help="Directory containing orders.csv")
    args = parser.parse_args()
    try:
        root = data_path(args.data_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Found {len(REQUIRED)} nonempty inputs in {root}")
    for name in REQUIRED:
        print(f"{name:32} {(root / name).stat().st_size:12,} bytes")


if __name__ == "__main__":
    main()
