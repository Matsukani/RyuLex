"""Publication projection of the native lx/mn/lxs model, adapted from Yabu (MIT)."""
from collections import defaultdict
import re
from .markup import keyval_pair, render_ryu, render_jp_prose, render_jp_ruby, tex_escape
from .sorting import compile_ignorable_for_sort, gojuon_sort_key, headkey_from_kana, headletter_from_kana

def value(row, mapping, slot):
	ref = mapping.get(slot)
	v = row.get(ref.split(".")[1]) if ref else None
	return "" if v is None else str(v)


def order(row, mapping):
	v = value(row, mapping, "order")
	try:
		return (0, int(v), row["id"])
	except ValueError:
		return (1, 0, row["id"])


def render_entries(data, config, profile, *, entry_id=None):
	head, mn, ex = (config.get(k, {}) for k in ("headword", "meaning", "example"))
	options = config.get("output", {})
	legacy = options.get("macro_style", "ryutex") == "legacy"
	sorting = config.get("sorting", {})
	ignore = compile_ignorable_for_sort(sorting.get("ignorable_chars", ""))
	lexemes = [r for r in data.tables["lx"] if entry_id is None or r["id"] == entry_id]
	if not lexemes:
		raise ValueError("No matching lexemes")
	meaning_index, example_index = defaultdict(list), defaultdict(list)
	for row in data.tables["mn"]:
		meaning_index[row["parent_id"]].append(row)
	for row in data.tables.get("lxs", []):
		example_index[row["parent_id"]].append(row)
	sort_field = sorting.get("field", head["kana"]).split(".")[1]
	lexemes.sort(key=lambda r: (gojuon_sort_key(str(r.get(sort_field) or ""), ignore), str(r.get(sort_field) or ""), r["id"]))
	lines, notices = [], []
	stats = {"lexemes": 0, "meanings": 0, "examples": 0, "examples_omitted_by_configuration": 0}
	previous = None
	for lx in lexemes:
		kana = value(lx, head, "kana")
		if not kana:
			raise ValueError("Missing typesetting headword: lx " + str(lx["id"]))
		headkey = headkey_from_kana(str(lx.get(sort_field) or ""), ignore)
		if sorting.get("headletters", True) and headkey and headkey != previous:
			letter = headletter_from_kana(str(lx.get(sort_field) or ""), ignore, sorting.get("headletter_mode", "auto"))
			lines.append(r"\LetterHead{" + tex_escape(letter) + "}")
			previous = headkey
		h = [keyval_pair("kana", render_ryu(kana, profile))]
		for slot, key in (("phonetic", "ipa"), ("pos", "pos"), ("accent", "acc"), ("category", "cat"), ("conjugation_class", "rui"), ("paradigm", "para")):
			if value(lx, head, slot):
				h.append(keyval_pair(key, render_ryu(value(lx, head, slot), profile, "paradigm") if slot == "paradigm" else tex_escape(value(lx, head, slot))))
		senses = sorted(meaning_index[lx["id"]], key=lambda r: order(r, mn))
		if not senses:
			raise ValueError("Lexeme without meanings: " + str(lx["id"]))
		seen_orders = set()
		blocks = []
		for meaning in senses:
			number = value(meaning, mn, "order")
			if "order" in mn and (number in seen_orders or not number):
				notices.append({"kind": "mn", "id": meaning["id"], "issue": "duplicate_or_missing_order"})
			seen_orders.add(number)
			gloss_raw = value(meaning, mn, "gloss")
			ruby = value(meaning, mn, "ruby")
			gloss = render_jp_ruby(ruby, profile) if ruby else render_jp_prose(gloss_raw, profile)
			expl = render_jp_prose(value(meaning, mn, "explanation"), profile)
			meta = value(meaning, mn, "meta")
			grammar = value(meaning, mn, "grammar")
			if meta and options.get("include_explanation_meta", False):
				label = "［" + tex_escape(meta) + "］" if legacy else r"\RyuExplanationMeta{" + tex_escape(meta) + "}"
				expl = label + expl
			if grammar and options.get("include_grammar", True):
				label = "［文法］" + render_jp_prose(grammar, profile) if legacy else r"\RyuGrammar{" + render_jp_prose(grammar, profile) + "}"
				expl += (r"\enspace " if expl else "") + label
			notes = value(meaning, mn, "notes")
			if notes:
				label = "［" + render_jp_prose(notes, profile) + "］" if legacy else r"\RyuMeaningNote{" + render_jp_prose(notes, profile) + "}"
				expl += (r"\enspace " if expl else "") + label
			if not gloss_raw and not ruby and not expl:
				notices.append({"kind": "mn", "id": meaning["id"], "issue": "empty_gloss_and_explanation"})
			examples = []
			related = sorted(example_index[meaning["id"]], key=lambda r: order(r, ex))
			if options.get("include_examples", True):
				example_orders = set()
				for example in related:
					number = value(example, ex, "order")
					if "order" in ex and (not number or number in example_orders):
						notices.append({"kind": "lxs", "id": example["id"], "issue": "duplicate_or_missing_order"})
					example_orders.add(number)
					k = value(example, ex, "kana")
					phonetic = value(example, ex, "phonetic")
					jp = value(example, ex, "translation")
					if not k:
						# Preserve a phonetic-only observation instead of silently
						# deleting it; report that kana typesetting needs review.
						notices.append({"kind": "lxs", "id": example["id"], "issue": "missing_kana"})
					if not jp:
						notices.append({"kind": "lxs", "id": example["id"], "issue": "missing_translation"})
					if not k and not phonetic:
						raise ValueError("Example has no printable transcription: " + str(example["id"]))
					ipa = tex_escape(phonetic) if options.get("include_example_phonetic", False) or not k else ""
					if options.get("include_example_meta", True) and value(example, ex, "meta"):
						label = render_jp_prose(value(example, ex, "meta"), profile)
						examples.append("［" + label + "］" if legacy else r"\RyuExampleMeta{" + label + "}")
					if legacy:
						if ipa:
							raise ValueError("Legacy \\reibun cannot print phonetic transcription: lxs.id=" + str(example["id"]) + "; use output.macro_style=ryutex")
						examples.append(r"\reibun{" + render_ryu(k, profile, "example") + "}{" + render_jp_prose(jp, profile) + "}")
					else:
						examples.append(r"\RyuExample{" + render_ryu(k, profile, "example") + "}{" + ipa + "}{" + render_jp_prose(jp, profile) + "}")
					stats["examples"] += 1
			else:
				stats["examples_omitted_by_configuration"] += len(related)
			blocks.append(r"\ryumeaning{" + gloss + "}{" + expl + "}{" + "".join(examples) + "}%")
			stats["meanings"] += 1
		tail = config.get("tail", {})
		tail_parts = [keyval_pair(key, render_jp_prose(value(lx, tail, slot), profile)) for slot, key in (("note", "note"), ("allomorph", "allo"), ("synonym", "syn")) if value(lx, tail, slot)]
		lines.append("% lx.id=" + str(lx["id"]))
		lines.append(r"\entry{\headPrint[" + ",".join(h) + r"]}{\MeaningsBlock{%" + "\n" + "\n".join(blocks) + "\n" + r"}}{\tailPrint[" + ",".join(tail_parts) + "]}")
		stats["lexemes"] += 1
	return "\n".join(lines) + "\n", stats, notices


def render_reverse(data, config, profile, *, entry_id=None):
	head, mn = config["headword"], config["meaning"]
	if "reading" not in mn:
		raise ValueError("Reverse index requires meaning.reading")
	ignore = compile_ignorable_for_sort(config.get("sorting", {}).get("ignorable_chars", ""))
	lexemes = {r["id"]: r for r in data.tables["lx"] if entry_id is None or r["id"] == entry_id}
	if not lexemes:
		raise ValueError("No matching lexemes")
	buckets, missing = defaultdict(dict), []
	sort_slot = config.get("sorting", {}).get("field", head["kana"]).split(".")[1]
	def split(s):
		s = s.strip()
		if not s:
			return []
		return [part.strip() for part in s.removesuffix("。").split("。")]
	def trim(s):
		return re.sub(r"^（[^）]*）", "", s).strip()
	for sense in data.tables["mn"]:
		if sense["parent_id"] not in lexemes:
			continue
		gloss, reading = split(value(sense, mn, "gloss")), split(value(sense, mn, "reading"))
		if not gloss and not reading:
			continue
		if not gloss or len(gloss) != len(reading):
			missing.append({"kind": "mn", "id": sense["id"], "issue": "missing_or_mismatched_reading"})
			continue
		raw = value(lexemes[sense["parent_id"]], head, "kana")
		if not raw:
			raise ValueError("Missing reverse-index headword for meaning " + str(sense["id"]))
		for kanji, yomi in zip(gloss, reading):
			trimmed = (trim(kanji), trim(yomi))
			if not all(trimmed):
				missing.append({"kind": "mn", "id": sense["id"], "issue": "empty_reverse_item"})
				continue
			label = render_ryu(raw, profile)
			m = re.match(r"^（([^）]*)）", kanji)
			if m:
				label = "〔" + render_jp_prose(m.group(1), profile) + r"\ntilde{}〕" + label
			buckets[trimmed][label] = str(lexemes[sense["parent_id"]].get(sort_slot) or raw)
	if missing and config.get("output", {}).get("reverse_missing_readings", "error") == "error":
		raise ValueError("Reverse index blocked by {} missing/mismatched reading items; first meaning IDs: {}".format(len(missing), [r["id"] for r in missing[:20]]))
	if not buckets:
		raise ValueError("No usable reverse-index entries")
	lines = []
	for kanji, reading in sorted(buckets, key=lambda p: (gojuon_sort_key(p[1], ignore), p[1], p[0])):
		heads = sorted(buckets[kanji, reading].items(), key=lambda item: (gojuon_sort_key(item[1], ignore), item[1], item[0]))
		lines.append(r"\rentry{" + tex_escape(reading) + "}{" + (tex_escape(kanji) if kanji != reading else "") + "}{" + "、".join(label for label, _ in heads) + "}")
	return "\n".join(lines) + "\n", len(lines), missing


