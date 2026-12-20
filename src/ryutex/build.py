"""Create a local proof package; never edit the snapshot or an edited output."""
from datetime import date
from hashlib import sha256
from pathlib import Path
import json
import shutil
import subprocess
from tempfile import TemporaryDirectory
from . import __version__
from .config import load_config
from .markup import tex_escape
from .rendering import render_entries, render_reverse
from .snapshot import load_snapshot

FORMAT = "ryutex-build.v1"
DEFAULT_TEMPLATE = Path(__file__).parent / "templates/default"
TEMPLATE_EXTENSIONS = {".tex", ".bib", ".sty", ".cls", ".png", ".jpg", ".jpeg", ".pdf", ".md", ".eps"}

def digest(path):
	return sha256(Path(path).read_bytes()).hexdigest()

def inventory(root, *, omit_report=False):
	result = {}
	for path in sorted(root.rglob("*")):
		if path.is_symlink():
			raise ValueError("Symlink not allowed in a build package: " + str(path))
		if path.is_file() and not (omit_report and path == root / "build_report.json"):
			result[path.relative_to(root).as_posix()] = {"sha256": digest(path), "size": path.stat().st_size}
		elif not path.is_dir() and not path.is_file():
			raise ValueError("Unsupported path: " + str(path))
	return result

def replaceable(path):
	if not path.is_dir() or path.is_symlink():
		return False
	try:
		report_path = path / "build_report.json"
		if report_path.is_symlink():
			return False
		report = json.loads(report_path.read_bytes())
		return report.get("format") == FORMAT and report["files"] == inventory(path, omit_report=True)
	except (OSError, ValueError, TypeError, KeyError):
		return False

def copy_template(template, work, *, reserved=()):
	if template.is_symlink() or not template.is_dir():
		raise ValueError("Template directory is missing or a symlink: " + str(template))
	for path in sorted(template.rglob("*")):
		if path.is_symlink():
			raise ValueError("Template symlinks are not allowed: " + str(path))
		if not path.is_file():
			continue
		rel = path.relative_to(template)
		if rel.as_posix() in {"entries.tex", "reverse.tex", "document.tex", "kumiban.toml", "build_report.json", "main.pdf"} or rel.as_posix() in reserved:
			raise ValueError("Template contains reserved output: " + str(rel))
		if path.suffix.lower() not in TEMPLATE_EXTENSIONS and path.name != "LICENSE.RyuLex":
			continue
		dest = work / rel
		dest.parent.mkdir(parents=True, exist_ok=True)
		shutil.copyfile(path, dest)
	if not (work / "main.tex").is_file():
		raise ValueError("Missing template main.tex")
	return inventory(work)

def overlaps(a, b):
	return a == b or a.is_relative_to(b) or b.is_relative_to(a)

def validate_dest(dest, snapshot, settings, template, replace):
	if dest.is_symlink() or any(p.is_symlink() for p in dest.parents):
		raise ValueError("Refusing symlink output path")
	# Snapshot sibling revisions, settings file, and template are protected.
	for protected in (snapshot.parent, settings, template):
		if overlaps(dest.resolve(), protected.resolve()):
			raise ValueError("Output overlaps protected input: " + str(protected))
	# Refuse outputs into any other existing native snapshot.
	if any((p / "manifest.json").is_file() for p in [dest, *dest.parents]):
		raise ValueError("Output lies inside a snapshot or manifest directory")
	if dest.exists() and (not replace or not replaceable(dest)):
		raise ValueError("Output exists; choose a new directory or --replace an unchanged generated package")

def build(snapshot, settings, *, output=None, entries=True, reverse=False, entry_id=None, replace=False, pdf=False, date_stamped=False):
	if not entries and not reverse:
		raise ValueError("Select entries or reverse index")
	snapshot = Path(snapshot).resolve()
	settings = Path(settings).resolve()
	data, manifest, raw_manifest = load_snapshot(snapshot)
	settings_bytes = settings.read_bytes()
	config, profile = load_config(settings, data, entries=entries, reverse=reverse, content=settings_bytes)
	spec = config.get("template", {})
	template = (settings.parent / spec["path"]) if "path" in spec else DEFAULT_TEMPLATE
	if template.is_symlink():
		raise ValueError("Template must not be a symlink")
	template = template.resolve()
	version = manifest["snapshot_id"]
	# Snapshot labels may originate outside the registry; never allow them to be paths.
	if not isinstance(version, str) or not version or Path(version).name != version or version in (".", "..") or "\\" in version:
		raise ValueError("Invalid snapshot label")
	name = version + ("-entry-" + str(entry_id) if entry_id is not None else "")
	if entry_id is not None and type(entry_id) is not int:
		raise ValueError("entry_id must be an integer")
	dest = Path(output or settings.parent / "build" / name).absolute()
	validate_dest(dest, snapshot, settings, template, replace)
	# Render before creating a build directory; errors never replace an old package.
	results, report = {}, {
		"format": FORMAT, "ryutex_version": __version__, "dataset_id": manifest["dataset_id"],
		"snapshot_id": version, "snapshot_content_sha256": manifest.get("content_sha256"),
		"snapshot_manifest_sha256": sha256(raw_manifest).hexdigest(),
		"original_validation_scope": data.report["original_validation_scope"],
		"dependency_state": data.report.get("dependency_state"),
		"dataset_dependencies": data.report.get("dataset_dependencies", {}),
		"external_dependencies_rechecked": False,
		"source_warning_count": len(data.report.get("warnings", [])),
		"settings_sha256": sha256(settings_bytes).hexdigest(),
		"converter_sha256": {p.name: digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
		"entry_id": entry_id, "entries": entries, "reverse": reverse, "warnings": [],
	}
	if entries:
		results["entries.tex"], report["entry_counts"], warnings = render_entries(data, config, profile, entry_id=entry_id)
		report["warnings"].extend(warnings)
	if reverse:
		results["reverse.tex"], report["reverse_entries"], warnings = render_reverse(data, config, profile, entry_id=entry_id)
		report["warnings"].extend(warnings)
	if date_stamped:
		stamp = date.today().strftime("%y%m%d")
		report["date_stamp"] = stamp
		report["date_stamped_files"] = []
		for stem in ("entries", "reverse"):
			if stem + ".tex" in results:
				name = stem + "_" + stamp + ".tex"
				results[name] = results[stem + ".tex"]
				report["date_stamped_files"].append(name)
	doc = config.get("document", {})
	results["document.tex"] = "\n".join("\\" + key + "{" + tex_escape(doc.get(key, fallback)) + "}" for key, fallback in (
		("title", data.metadata.get("title") or data.metadata.get("dataset_name") or "辞典"),
		("author", ""), ("date", "編集・組版確認版"))) + "\n"
	dest.parent.mkdir(parents=True, exist_ok=True)
	with TemporaryDirectory(prefix=".ryutex-", dir=dest.parent) as temp:
		work = Path(temp) / "package"
		work.mkdir()
		report["template_files"] = copy_template(template, work, reserved=results)
		for name, value in results.items():
			(work / name).write_text(value, encoding="utf-8")
		(work / "kumiban.toml").write_bytes(settings_bytes)
		if pdf:
			engine = shutil.which("lualatex")
			if not engine:
				raise ValueError("LuaLaTeX is not installed")
			for _ in range(2):
				run = subprocess.run([engine, "-no-shell-escape", "-halt-on-error", "-interaction=nonstopmode", "main.tex"], cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=600)
				if run.returncode:
					raise ValueError("LuaLaTeX failed:\n" + "\n".join(run.stdout.splitlines()[-35:]))
			if not (work / "main.pdf").is_file():
				raise ValueError("LuaLaTeX did not generate main.pdf")
			report["pdf"] = "main.pdf"
		if (snapshot / "manifest.json").read_bytes() != raw_manifest or settings.read_bytes() != settings_bytes:
			raise ValueError("Input changed during build")
		report["files"] = inventory(work)
		(work / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
		validate_dest(dest, snapshot, settings, template, replace)
		if dest.exists():
			backup = Path(temp) / "previous"
			dest.rename(backup)
			try:
				work.rename(dest)
			except BaseException:
				backup.rename(dest)
				raise
		else:
			work.rename(dest)
	return {"status": "created", "path": str(dest), **report}
