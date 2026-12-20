import json
import os
from pathlib import Path
import subprocess

import pytest
from nrdb_data import export_snapshot

from ryutex import build
from ryutex.cli import main
from ryutex.markup import OrthoProfile, NormRule, EnclosureRule, tex_escape, render_ryu, render_jp_prose, render_jp_ruby
from ryutex.sorting import compile_ignorable_for_sort, gojuon_sort_key
import re

SETTINGS = """
[headword]
kana = "lx.transcription1"
phonetic = "lx.transcription2"
category = "lx.semantic_category"

[meaning]
gloss = "mn.meaning_jp"
reading = "mn.meaning_reading"
ruby = "mn.meaning_ruby"
notes = "mn.notes"
order = "mn.meaning_number"
explanation = "mn.explanation_jp"

[sorting]
ignorable_chars = "｢￢"

[orthography.kana]
headword = "katakana"
example = "hiragana"
embedded = "katakana"

[orthography.replacements]
"　" = '\\ws{}'
"｢" = '\\josho{}'
"￢" = '\\kako{}'

[orthography.pitch]
flat_command = "fpitch"
label_tex = '\\acc{}'
"""
EXAMPLES = """
[example]
kana = "lxs.transcription1"
phonetic = "lxs.transcription2"
translation = "lxs.translation_jp"
"""

def fixture(root, *, examples=True, missing_reading=False, missing_example_kana=True):
	src = root / "source"
	src.mkdir()
	(src / "lx.tsv").write_text("id\tdia\tkana\tform\tcat\n2\t39\tいー\ti:\t植物\n1\t39\tあー\ta:\t名物\n", encoding="utf-8")
	(src / "mn.tsv").write_text(
		"id\tlx\tnb\tgloss\treading\truby\tnotes\tcomment\tprivate\n"
		"11\t1\t2\t川\tかわ\t川（かわ）\t語義二\t\tSECRET\n"
		"10\t1\t1\t粟\tあわ\t粟（あわ）\t語義一\tアクセント：〈《あー》〉\tSECRET\n"
		"20\t2\t1\t家\t" + ("" if missing_reading else "いえ") + "\t\t\t\tSECRET\n", encoding="utf-8")
	doc = {"format":"nrdb-model.v2","dataset_name":"fixture","stable_dataset_id":"fixture","dataset_type":"lexicon","source":"source","title":"組版テスト",
		"dependencies":{"doculects":{}}, "external_components":{"dia":["doculects","dia"]},
		"extensions":{"fields":{"semantic_category":{"type":"string","category":"classification","mode":"source","description":"category"},
		"private_memo":{"type":"string","category":"explanation","mode":"source","visibility":"private","description":"private memo"}}},
		"components":{
			"lx":{"sheet":"lx","fields":{"id":"id","dialect_id":"dia","transcription1":"kana","transcription2":"form"},"fields_extension":{"semantic_category":"cat"}},
			"mn":{"sheet":"mn","fields":{"id":"id","parent_id":"lx","meaning_number":"nb","meaning_jp":"gloss","meaning_reading":"reading","meaning_ruby":"ruby","notes":"notes","explanation_jp":"comment"},"fields_extension":{"private_memo":"private"}},
		}}
	if examples:
		(src / "ex.tsv").write_text("id\tmn\tkana\tform\tjp\n32\t10\tアー　ヌ\ta:\t例二\n31\t10\tアー\ta:\t例一\n33\t11\t" + ("" if missing_example_kana else "カー") + "\tka\t例三\n", encoding="utf-8")
		doc["components"]["lxs"] = {"sheet":"ex","fields":{"id":"id","parent_id":"mn","transcription1":"kana","transcription2":"form","translation_jp":"jp"}}
	contract = root / "contract.json"
	contract.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
	version = root / "versions/v001"
	export_snapshot(contract, version, source=src, editorial=True, snapshot_id="v001")
	settings = root / "kumiban/kumiban.toml"
	settings.parent.mkdir()
	settings.write_text(SETTINGS + (EXAMPLES if examples else ""), encoding="utf-8")
	registry = root / "config/datasets.toml"
	registry.parent.mkdir()
	registry.write_text('[datasets.fixture]\ncontract = "contract.json"\nsnapshot_dir = "versions"\n')
	return version, settings, registry

def test_markup():
	profile = OrthoProfile({"　":r"\ws{}"}, kana_modes={"headword":"katakana","example":"hiragana","embedded":"katakana"}, flat_pitch_command="fpitch", accent_label_tex=r"\acc{}")
	assert tex_escape(r"a\b_%") == r"a\textbackslash{}b\_\%"
	assert render_ryu("ぴとぅ　やー",profile) == r"ピトゥ\ws{}ヤー"
	assert render_ryu("ピトゥ　ヤー",profile,"example") == r"ぴとぅ\ws{}やー"
	assert render_jp_prose("日本語　〈ぴとぅ　やー〉",profile) == r"日本語　\emb{ピトゥ\ws{}ヤー}"
	assert render_jp_prose("アクセント：〈うす↓ぬ　《ふぁーなま》〉",profile) == r"\acc{}\emb{ウス↓ヌ\ws{}}\fpitch{ファーナマ}"
	assert render_jp_prose("〈《かー》〉語〔ご〕",profile) == r"\fpitch{カー}\ruby[g]{語}{ご}"
	assert render_jp_ruby("引（ひ）っ（）提（さ）げる",profile) == r"\ruby[g]{引}{ひ}っ\ruby[g]{提}{さ}げる"
	assert render_jp_prose("真〔ま〕｜栄〔え〕｜里〔ざと〕村の｜渾名〔あだな〕",profile) == r"\ruby[g]{真}{ま}\ruby[g]{栄}{え}\ruby[g]{里}{ざと}村の\ruby[g]{渾名}{あだな}"
	assert render_jp_prose(r"〈\input{file}〉",profile) == r"\emb{\textbackslash{}input\{file\}}"
	profile = OrthoProfile({"x":r"\ws{}"}, (NormRule(re.compile("ws"),"BAD"),), (EnclosureRule(re.compile("[%]+"),"emb"),))
	assert render_ryu("x%%",profile) == r"\ws{}\emb{\%\%}"

def test_sort():
	ignore = compile_ignorable_for_sort("｢￢")
	assert gojuon_sort_key("｢ア￢",ignore) == gojuon_sort_key("あ",ignore)
	assert gojuon_sort_key("ア"*40+"イ",ignore) != gojuon_sort_key("ア"*40+"ウ",ignore)

def test_proof(tmp_path):
	version, settings, _ = fixture(tmp_path)
	before = {p: p.read_bytes() for p in version.iterdir()}
	r = build(version,settings,reverse=True)
	out = Path(r["path"])
	tex = (out / "entries.tex").read_text()
	assert "SECRET" not in tex and r"\fpitch{アー}" in tex and r"\ruby[g]{粟}{あわ}" in tex
	assert "cat={名物}" in tex and r"\RyuMeaningNote{語義一}" in tex
	assert tex.index("lx.id=1") < tex.index("lx.id=2")
	assert tex.index("語義一") < tex.index("語義二") and tex.index("例一") < tex.index("例二")
	assert r"\RyuExample{あー\ws{}ぬ}" in tex and r"\RyuExample{}{ka}{例三}" in tex
	assert r["entry_counts"] == {"lexemes":2,"meanings":3,"examples":3,"examples_omitted_by_configuration":0}
	assert r["reverse_entries"] == 3
	assert r["original_validation_scope"] == "editorial_internal_structure"
	assert r["dependency_state"] == "unresolved" and r["dataset_dependencies"]["doculects"]["status"] == "unassigned"
	assert (out/"main.tex").is_file() and (out/"document.tex").is_file()
	assert build(version,settings,reverse=True,replace=True)["files"] == r["files"]
	assert {p: p.read_bytes() for p in version.iterdir()} == before
	one = build(version,settings,entry_id=1)
	assert one["entry_counts"]["lexemes"] == 1
	(out/"entries.tex").write_text("manual edit")
	with pytest.raises(ValueError,match="Output exists"):
		build(version,settings,replace=True)
	assert (out/"entries.tex").read_text() == "manual edit"

def test_without_examples_and_registry(tmp_path):
	version, settings, registry = fixture(tmp_path,examples=False)
	assert main(["build","fixture","--registry",str(registry),"--version","v001","--settings",str(settings)]) == 0
	r = json.loads((settings.parent/"build/v001/build_report.json").read_text())
	assert r["entry_counts"]["examples"] == 0
	assert r["snapshot_id"] == "v001"
	assert main(["build","fixture","--registry",str(registry),"--version","v002","--settings",str(settings)]) == 1

def test_privacy_and_tampering(tmp_path):
	version, settings, _ = fixture(tmp_path)
	settings.write_text(settings.read_text().replace("mn.notes","mn.private_memo"))
	with pytest.raises(ValueError,match="Private field"):
		build(version,settings)
	assert not (settings.parent/"build").exists()
	settings.write_text(settings.read_text().replace("mn.private_memo","mn.notes"))
	(version/"lx.tsv").write_text("changed")
	with pytest.raises(ValueError,match="payload mismatch"):
		build(version,settings)

def test_reverse_and_protected_paths(tmp_path):
	version, settings, _ = fixture(tmp_path,missing_reading=True)
	with pytest.raises(ValueError,match="missing/mismatched"):
		build(version,settings,reverse=True)
	assert not (settings.parent/"build").exists()
	settings.write_text(settings.read_text()+'\n[output]\nreverse_missing_readings = "skip"\n')
	report = build(version,settings,entries=False,reverse=True)
	assert report["reverse_entries"] == 2
	assert report["warnings"][0]["id"] == 20
	with pytest.raises(ValueError,match="protected input"):
		build(version,settings,output=version/"bad")
	with pytest.raises(ValueError,match="protected input"):
		build(version,settings,output=tmp_path)

def test_missing_required_mapping(tmp_path):
	version, settings, _ = fixture(tmp_path)
	settings.write_text(SETTINGS)
	with pytest.raises(ValueError,match="Examples present"):
		build(version,settings)
	settings.write_text(SETTINGS+'\n[output]\ninclude_examples=false\n')
	assert build(version,settings)["entry_counts"]["examples_omitted_by_configuration"] == 3

@pytest.mark.skipif(os.environ.get("RYUTEX_TEST_PDF") != "1",reason="Optional local LuaLaTeX smoke")
def test_pdf(tmp_path):
	version, settings, _ = fixture(tmp_path)
	report = build(version,settings,reverse=True,pdf=True)
	assert (Path(report["path"])/"main.pdf").read_bytes().startswith(b"%PDF")

def test_failed_pdf_preserves_old_package(tmp_path, monkeypatch):
	version, settings, _ = fixture(tmp_path)
	report = build(version,settings)
	out = Path(report["path"])
	before = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
	monkeypatch.setattr("shutil.which",lambda path: "/fake/lualatex")
	def fail(args, **kwargs):
		assert "-no-shell-escape" in args and "-halt-on-error" in args
		return subprocess.CompletedProcess(args,1,stdout="test compiler failed")
	monkeypatch.setattr("subprocess.run",fail)
	with pytest.raises(ValueError,match="test compiler failed"):
		build(version,settings,replace=True,pdf=True)
	assert {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()} == before


def test_pdf_invocation_two_passes(tmp_path, monkeypatch):
	version, settings, _ = fixture(tmp_path)
	calls = []
	monkeypatch.setattr("shutil.which",lambda path: "/fake/lualatex")
	def compile_mock(args, **kwargs):
		calls.append(args)
		(kwargs["cwd"]/"main.pdf").write_bytes(b"%PDF-mock")
		return subprocess.CompletedProcess(args,0,stdout="")
	monkeypatch.setattr("subprocess.run",compile_mock)
	result = build(version,settings,pdf=True)
	assert len(calls) == 2
	assert result["pdf"] == "main.pdf" and "main.pdf" in result["files"]


def test_local_template_and_symlink_protection(tmp_path):
	version, settings, _ = fixture(tmp_path,examples=False)
	template = settings.parent/"ryutex"
	template.mkdir()
	(template/"main.tex").write_text("% trusted custom layout")
	settings.write_text(settings.read_text()+'\n[template]\npath="ryutex"\n')
	report = build(version,settings)
	assert (Path(report["path"])/"main.tex").read_text() == "% trusted custom layout"
	(template/"bad.tex").symlink_to(settings)
	with pytest.raises(ValueError,match="symlink"):
		build(version,settings,replace=True)


def test_legacy_macros(tmp_path):
	version, settings, _ = fixture(tmp_path, missing_example_kana=False)
	# Exercise every newer annotation command using valid fixture fields.
	config = settings.read_text().replace('notes = "mn.notes"', 'notes = "mn.notes"\ngrammar = "mn.notes"\nmeta = "mn.meaning_reading"')
	config = config.replace('translation = "lxs.translation_jp"', 'translation = "lxs.translation_jp"\nmeta = "lxs.translation_jp"')
	settings.write_text(config + '\n[output]\ninclude_explanation_meta=true\n')
	modern = build(version, settings, reverse=True)
	modern_tex = (Path(modern["path"]) / "entries.tex").read_text()
	for macro in ("RyuExample", "RyuExampleMeta", "RyuGrammar", "RyuMeaningNote", "RyuExplanationMeta"):
		assert ("\\" + macro + "{") in modern_tex
	settings.write_text(settings.read_text().replace(r"\ws{}", r"\s{}") + 'macro_style="legacy"\n')
	legacy = build(version, settings, reverse=True, replace=True)
	tex = (Path(legacy["path"]) / "entries.tex").read_text()
	assert r"\Ryu" not in tex
	assert r"\reibun{あー\s{}ぬ}{例二}" in tex
	assert r"\reibun{かー}{例三}" in tex
	assert "［文法］語義一" in tex and "［語義一］" in tex
	assert "［あわ］" in tex and "［例一］" in tex
	assert tex.count(r"\reibun{") == 3
	assert legacy["entry_counts"] == modern["entry_counts"]
	assert legacy["reverse_entries"] == modern["reverse_entries"]
	assert r"\providecommand{\s}{\ws}" in (Path(legacy["path"]) / "settings/d_commands.tex").read_text()


def test_legacy_rejects_phonetic_fallback(tmp_path):
	version, settings, _ = fixture(tmp_path)
	old = build(version, settings)
	out = Path(old["path"])
	before = (out / "entries.tex").read_bytes()
	settings.write_text(settings.read_text() + '\n[output]\nmacro_style="legacy"\n')
	with pytest.raises(ValueError, match="lxs.id=33"):
		build(version, settings, replace=True)
	assert (out / "entries.tex").read_bytes() == before
	# Reverse-only does not render examples.
	assert build(version, settings, entries=False, reverse=True, output=tmp_path/"reverse")["reverse_entries"] == 3


def test_legacy_rejects_requested_example_phonetic(tmp_path):
	version, settings, _ = fixture(tmp_path, missing_example_kana=False)
	settings.write_text(settings.read_text() + '\n[output]\nmacro_style="legacy"\ninclude_example_phonetic=true\n')
	with pytest.raises(ValueError, match="lxs.id=31"):
		build(version, settings)
	assert not (settings.parent/"build").exists()


@pytest.mark.parametrize("style", ['"unknown"', "true"])
def test_invalid_macro_style(tmp_path, style):
	version, settings, _ = fixture(tmp_path, examples=False)
	settings.write_text(settings.read_text() + '\n[output]\nmacro_style=' + style + '\n')
	with pytest.raises(ValueError, match="Invalid output configuration"):
		build(version, settings)
	assert not (settings.parent/"build").exists()


@pytest.fixture
def fixed_build_date(monkeypatch):
	from datetime import date
	from importlib import import_module

	class BuildDate(date):
		@classmethod
		def today(cls):
			return cls(2026, 12, 20)

	monkeypatch.setattr(import_module("ryutex.build"), "date", BuildDate)


@pytest.mark.parametrize("selection,stems", [
	([], ("entries",)),
	(["--reverse"], ("reverse",)),
	(["--entries", "--reverse"], ("entries", "reverse")),
])
def test_date_stamped_files(tmp_path, fixed_build_date, selection, stems):
	version, settings, _ = fixture(tmp_path)
	assert main(["build", "--snapshot", str(version), "--settings", str(settings), "--date-stamped", *selection]) == 0
	out = settings.parent / "build/v001"
	report = json.loads((out / "build_report.json").read_text())
	assert report["date_stamp"] == "261220"
	assert report["date_stamped_files"] == [stem + "_261220.tex" for stem in stems]
	for stem in ("entries", "reverse"):
		original = stem + ".tex"
		dated = stem + "_261220.tex"
		if stem in stems:
			assert (out / dated).read_bytes() == (out / original).read_bytes()
			assert report["files"][dated] == report["files"][original]
		else:
			assert not (out / dated).exists() and not (out / original).exists()
	assert (out / "main.tex").is_file()


def test_date_stamped_replacement(tmp_path, fixed_build_date):
	version, settings, _ = fixture(tmp_path)
	report = build(version, settings)
	out = Path(report["path"])
	assert not list(out.glob("entries_*.tex"))
	build(version, settings, date_stamped=True, replace=True)
	dated = out / "entries_261220.tex"
	assert dated.is_file()
	dated.write_text("manual edit")
	with pytest.raises(ValueError, match="Output exists"):
		build(version, settings, date_stamped=True, replace=True)
	assert dated.read_text() == "manual edit"


def test_date_stamped_template_collision(tmp_path, fixed_build_date):
	version, settings, _ = fixture(tmp_path)
	template = settings.parent / "ryutex"
	template.mkdir()
	(template / "main.tex").write_text(r"\input{entries}")
	collision = template / "entries_261220.tex"
	collision.write_text("trusted template resource")
	settings.write_text(settings.read_text() + '\n[template]\npath="ryutex"\n')
	with pytest.raises(ValueError, match="Template contains reserved output: entries_261220.tex"):
		build(version, settings, date_stamped=True)
	assert collision.read_text() == "trusted template resource"
	assert not (settings.parent / "build/v001").exists()
