"""Use the shared native reader and registry API; no spreadsheet interpretation."""
from pathlib import Path
import json

def backend():
	try:
		import nrdb_data
		for name in ("read_snapshot", "load_registry", "available_versions"):
			if not callable(getattr(nrdb_data, name, None)):
				raise ImportError(name)
	except ImportError as exc:
		raise ValueError("Install a current nrdb-data checkout in this Python environment") from exc
	return nrdb_data

def locate(dataset, *, registry=None, version="latest"):
	api = backend()
	reg = api.load_registry(registry)
	if dataset in reg.external:
		from nrdb_data.acquisition import cached_snapshots
		paths = cached_snapshots(reg.external[dataset])
		if not paths:
			raise ValueError("No local snapshot; pull the registered dataset first")
		versions = [(p, None) for p in paths]
	else:
		versions = api.available_versions(reg.select(dataset))
	if not versions:
		raise ValueError("No registered snapshots; create a version first")
	if version == "latest":
		return versions[-1][0]
	for path, _ in versions:
		if path.name == version:
			return path
	raise ValueError("Unknown snapshot version: " + version)

def load_snapshot(path):
	path = Path(path).resolve()
	manifest_path = path / "manifest.json"
	before = manifest_path.read_bytes()
	data = backend().read_snapshot(path)
	if manifest_path.read_bytes() != before:
		raise ValueError("Snapshot manifest changed during verification")
	manifest = json.loads(before)
	if manifest.get("dataset_type") != "lexicon" or not {"lx", "mn"} <= data.tables.keys():
		raise ValueError("RyuTeX requires a native lexicon snapshot with lx and mn")
	return data, manifest, before
