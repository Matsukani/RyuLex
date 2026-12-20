"""Headless RyuTeX command."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from . import __version__, build
from .snapshot import locate

def parser():
	p = argparse.ArgumentParser(description="Generate a local TeX/PDF dictionary proof from a verified nrdb-data lexicon snapshot.")
	p.add_argument("--version", action="version", version=__version__)
	sub = p.add_subparsers(dest="command", required=True)
	b = sub.add_parser("build", help="Build a dictionary proof", description="Use an explicit snapshot directory or a registered local dataset. Writes only a generated proof package; never edits source data or publishes online.")
	b.add_argument("dataset", nargs="?", help="Dataset alias in the local nrdb-data registry (omit with --snapshot).")
	b.add_argument("--snapshot", type=Path, help="Explicit native snapshot directory.")
	b.add_argument("--registry", type=Path, help="Dataset registry; defaults to nrdb-data discovery.")
	b.add_argument("--version", default=None, help="Registered version (default latest; incompatible with --snapshot).")
	b.add_argument("--settings", type=Path, required=True, help="Publication TOML with semantic printing-slot bindings.")
	b.add_argument("-o", "--output", type=Path, help="New build directory; default SETTINGS_DIR/build/SNAPSHOT_ID.")
	b.add_argument("--entries", action="store_true", help="Generate forward entries (default when no output selection supplied).")
	b.add_argument("--reverse", action="store_true", help="Generate reverse index; use with --entries for both.")
	b.add_argument("--date-stamped", action="store_true", help="Also write selected TeX files with a local YYMMDD date suffix for Overleaf.")
	b.add_argument("--entry-id", type=int, help="Preview a single stable lexeme ID.")
	b.add_argument("--pdf", action="store_true", help="Compile the proof using locally installed LuaLaTeX (two passes; no shell escape).")
	b.add_argument("--replace", action="store_true", help="Replace only an unchanged prior RyuTeX package; never overwrite edited files.")
	b.add_argument("--json", action="store_true", help="Print machine-readable build report.")
	return p

def main(argv=None):
	p = parser()
	args = p.parse_args(argv)
	if bool(args.dataset) == bool(args.snapshot):
		p.error("select exactly one dataset alias or --snapshot")
	if args.snapshot and (args.registry is not None or args.version is not None):
		p.error("--registry and --version require a dataset alias")
	try:
		path = args.snapshot or locate(args.dataset, registry=args.registry, version=args.version or "latest")
		report = build(path, args.settings, output=args.output, entries=args.entries or not args.reverse, reverse=args.reverse, entry_id=args.entry_id, replace=args.replace, pdf=args.pdf, date_stamped=args.date_stamped)
	except (ValueError, OSError, re.error, subprocess.SubprocessError) as exc:
		print("error: " + str(exc), file=sys.stderr)
		return 1
	if args.json:
		print(json.dumps(report, ensure_ascii=False, indent=2))
	else:
		print("Created: " + report["path"])
		print("Snapshot: " + report["snapshot_id"])
		if "entry_counts" in report:
			print("Entries: " + str(report["entry_counts"]))
		if "reverse_entries" in report:
			print("Reverse entries: " + str(report["reverse_entries"]))
		if report.get("date_stamped_files"):
			print("Date-stamped files: " + ", ".join(report["date_stamped_files"]))
		print("Build warnings: " + str(len(report["warnings"])))
		print("Original validation: " + report["original_validation_scope"])
		print("Build report: build_report.json")
	return 0

if __name__ == "__main__":
	raise SystemExit(main())
