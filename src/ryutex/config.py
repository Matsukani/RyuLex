"""Validate publication-only settings against a verified snapshot's model."""
from pathlib import Path
import re
import tomllib
from .markup import OrthoProfile, NormRule, EnclosureRule, DEFAULT_RUBY_BOUNDARIES

SLOTS = {
	"headword": ("lx", {"kana", "phonetic", "pos", "accent", "category", "conjugation_class", "paradigm"}),
	"meaning": ("mn", {"gloss", "ruby", "reading", "explanation", "grammar", "meta", "notes", "order"}),
	"example": ("lxs", {"kana", "phonetic", "translation", "meta", "order"}),
	"tail": ("lx", {"note", "allomorph", "synonym"}),
}

def checked(section, values, allowed):
	if not isinstance(values, dict) or set(values) - allowed:
		raise ValueError("Unknown or invalid " + section + " settings")
	return values

def text(value, label):
	if not isinstance(value, str):
		raise ValueError(label + " must be a string")
	return value

def load_config(path, data, *, entries=True, reverse=False, content=None):
	config = tomllib.loads(content.decode("utf-8") if content is not None else Path(path).read_text(encoding="utf-8"))
	checked("publication", config, set(SLOTS) | {"sorting", "orthography", "output", "template", "document"})
	columns = data.report["snapshot_columns"]
	def check_ref(ref, kind):
		if not isinstance(ref, str) or ref.count(".") != 1 or not ref.startswith(kind + "."):
			raise ValueError("Expected semantic field in " + kind + ": " + str(ref))
		name = ref.split(".")[1]
		if name not in columns.get(kind, ()):
			raise ValueError("Field not supplied in this snapshot: " + ref)
		if data.model[kind]["fields"][name].get("visibility") == "private":
			raise ValueError("Private field cannot be used for typesetting: " + ref)
	for section, (kind, slots) in SLOTS.items():
		mapping = checked(section, config.get(section, {}), slots)
		for ref in mapping.values():
			check_ref(ref, kind)
	for section, slot in [("headword", "kana"), ("meaning", "gloss")] + ([("meaning", "reading")] if reverse else []):
		if slot not in config.get(section, {}):
			raise ValueError("Missing required typesetting slot: " + section + "." + slot)
	sorting = checked("sorting", config.get("sorting", {}), {"field", "method", "ignorable_chars", "headletters", "headletter_mode"})
	if sorting.get("method", "gojuon") != "gojuon" or sorting.get("headletter_mode", "auto") not in ("auto", "hiragana") or not isinstance(sorting.get("headletters", True), bool):
		raise ValueError("Invalid sorting configuration")
	text(sorting.get("ignorable_chars", ""), "sorting.ignorable_chars")
	check_ref(sorting.get("field", config["headword"]["kana"]), "lx")
	options = checked("output", config.get("output", {}), {"include_examples", "include_example_phonetic", "include_example_meta", "include_grammar", "include_explanation_meta", "reverse_missing_readings", "macro_style"})
	if (options.get("reverse_missing_readings", "error") not in ("error", "skip")
		or options.get("macro_style", "ryutex") not in ("ryutex", "legacy")
		or any(not isinstance(v, bool) for k,v in options.items() if k not in ("reverse_missing_readings", "macro_style"))):
		raise ValueError("Invalid output configuration")
	if entries and options.get("include_examples", True) and data.tables.get("lxs") and not ({"kana", "phonetic"} & config.get("example", {}).keys()):
		raise ValueError("Examples present: map example.kana or example.phonetic, or explicitly omit examples")
	ortho = checked("orthography", config.get("orthography", {}), {"replacements", "rules", "enclosures", "kana", "ruby", "pitch"})
	replacements = ortho.get("replacements", {})
	if not isinstance(replacements, dict) or any(not k or not isinstance(v, str) for k,v in replacements.items()):
		raise ValueError("Invalid orthography replacements")
	def specs(name, keys):
		items = ortho.get(name, [])
		if not isinstance(items, list) or any(not isinstance(s, dict) or set(s) != keys or any(not isinstance(v, str) for v in s.values()) for s in items):
			raise ValueError("Invalid orthography " + name)
		return items
	rules = tuple(NormRule(re.compile(s["pattern"]), s["replacement"]) for s in specs("rules", {"pattern", "replacement"}))
	enclosures = []
	for s in specs("enclosures", {"pattern", "command"}):
		if not re.fullmatch(r"[A-Za-z]+", s["command"]):
			raise ValueError("Invalid enclosure command")
		enclosures.append(EnclosureRule(re.compile(s["pattern"]), s["command"]))
	kana = checked("orthography.kana", ortho.get("kana", {}), {"headword", "example", "embedded", "paradigm"})
	if any(v not in ("preserve", "hiragana", "katakana") for v in kana.values()):
		raise ValueError("Invalid kana mode")
	ruby = checked("orthography.ruby", ortho.get("ruby", {}), {"boundaries"})
	pitch = checked("orthography.pitch", ortho.get("pitch", {}), {"flat_command", "label_tex"})
	flat = text(pitch.get("flat_command", ""), "flat_command")
	if flat and not re.fullmatch(r"[A-Za-z]+", flat):
		raise ValueError("Invalid flat pitch command")
	template = checked("template", config.get("template", {}), {"name", "path"})
	if template.get("name", "default") != "default" or ("name" in template and "path" in template):
		raise ValueError("Select built-in default or a template.path")
	if "path" in template:
		if not text(template["path"], "template.path").strip():
			raise ValueError("template.path must be nonempty")
	document = checked("document", config.get("document", {}), {"title", "author", "date"})
	for name, value in document.items():
		text(value, "document." + name)
	return config, OrthoProfile(replacements, rules, tuple(enclosures), kana, text(ruby.get("boundaries", DEFAULT_RUBY_BOUNDARIES), "ruby.boundaries"), flat, text(pitch.get("label_tex", ""), "pitch.label_tex"))
