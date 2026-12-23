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
    build = commands.add_parser("run", help="Rebuild local analysis from the immutable inputs")
    build.add_argument("--data-dir", type=Path)
    build.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    commands.add_parser(
        "phase2", parents=[build], add_help=False, help="Rebuild and run extended offline analysis"
    )
    publish = commands.add_parser("bundle", help="Build and validate the public dashboard data")
    publish.add_argument("--artifact-dir", type=Path, default=Path("artifacts"))
    publish.add_argument("--output-dir", type=Path, default=Path("app_data"))
    args = parser.parse_args()
    try:
        if args.command == "bundle":
            from .bundle import bundle

            print("Validated deployment data", bundle(args.artifact_dir, args.output_dir))
            return
        root = data_path(args.data_dir)
        if args.command in ("run", "phase2"):
            from .pipeline import phase2, run

            execute = phase2 if args.command == "phase2" else run
            print("Reports written to", execute(root, args.output_dir))
            return
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Found {len(REQUIRED)} nonempty inputs in {root}")
    for name in REQUIRED:
        print(f"{name:32} {(root / name).stat().st_size:12,} bytes")


if __name__ == "__main__":
    main()
