"""Source markup and trusted orthographic presentation rules (RyuLex/Yabu/Ohama, MIT)."""
from dataclasses import dataclass, field
import re

DEFAULT_RUBY_BOUNDARIES = "（）、。！？〈〉「」『』【】〔〕；：，．?!,;:.()"

@dataclass(frozen=True)
class NormRule:
	pat: re.Pattern
	repl: str

@dataclass(frozen=True)
class EnclosureRule:
	pat: re.Pattern
	command: str

@dataclass(frozen=True)
class OrthoProfile:
	replacements: dict = field(default_factory=dict)
	rules: tuple = ()
	enclosures: tuple = ()
	kana_modes: dict = field(default_factory=dict)
	ruby_boundaries: str = DEFAULT_RUBY_BOUNDARIES
	flat_pitch_command: str = ""
	accent_label_tex: str = ""

def tex_escape(s):
	replacements = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
	replacements.update({ch: "\\" + ch for ch in "%#$&_{}"})
	return "".join(replacements.get(ch, ch) for ch in str(s if s is not None else ""))

def hiragana(s):
	return "".join(chr(ord(ch)-0x60) if "ァ" <= ch <= "ヶ" else ch for ch in s)

def katakana(s):
	return "".join(chr(ord(ch)+0x60) if "ぁ" <= ch <= "ゖ" else ch for ch in s)

def normalize(s, profile):
	"""Match rules against source text, never against already emitted TeX.
	Literal (longest first), regex (configured order), enclosure, escaped text.
	Replacements are trusted TeX; enclosure content is escaped source text.
	"""
	out = []
	keys = sorted(profile.replacements, key=len, reverse=True)
	i = 0
	while i < len(s):
		key = next((k for k in keys if s.startswith(k, i)), None)
		if key is not None:
			out.append(profile.replacements[key])
			i += len(key)
			continue
		match = None
		for rule in profile.rules:
			match = rule.pat.match(s, i)
			if match and match.end() > i:
				out.append(rule.repl)
				break
			match = None
		if match:
			i = match.end()
			continue
		for enc in profile.enclosures:
			match = enc.pat.match(s, i)
			if match and match.end() > i:
				out.append("\\" + enc.command + "{" + tex_escape(match.group()) + "}")
				break
			match = None
		if match:
			i = match.end()
			continue
		out.append(tex_escape(s[i]))
		i += 1
	return "".join(out)

def render_ryu(s, profile, kana_field="headword", *, wrap_embedded=False):
	s = str(s or "")
	mode = profile.kana_modes.get(kana_field, "preserve")
	if mode == "katakana":
		s = katakana(s)
	elif mode == "hiragana":
		s = hiragana(s)
	def plain(t):
		rendered = normalize(t, profile)
		return r"\emb{" + rendered + "}" if wrap_embedded and rendered else rendered
	if not profile.flat_pitch_command:
		return plain(s)
	out, end = [], 0
	for match in re.finditer(r"《([^《》]+)》", s):
		out.append(plain(s[end:match.start()]))
		out.append("\\" + profile.flat_pitch_command + "{" + normalize(match.group(1), profile) + "}")
		end = match.end()
	out.append(plain(s[end:]))
	return "".join(out)

def render_jp_markup(s, profile, *, parenthetical=False):
	"""Parse markup in source before generating escaped TeX (Ohama)."""
	s = str(s or "")
	boundaries = re.escape(profile.ruby_boundaries + "｜〔〕〈〉《》\r\n")
	base = rf"[^{boundaries}]+"
	starts = rf"(?:\A|(?<=[{boundaries}])|｜)"
	patterns = [r"〈(?P<embedded>[^〉]*)〉"]
	if profile.flat_pitch_command:
		patterns.append(r"(?P<flat>《[^《》]+》)")
	if profile.accent_label_tex:
		patterns.append(r"(?P<accent_label>アクセント：)")
	patterns.append(rf"{starts}(?P<base>{base})〔(?P<reading>[^〔〕]+)〕")
	if parenthetical:
		pbase = rf"[^{boundaries}（）]+"
		patterns += [r"(?P<hard>（\s*）)", rf"(?P<pbase>{pbase})（(?P<preading>[^（）]+)）"]
	out, end = [], 0
	for m in re.finditer("|".join(patterns), s):
		out.append(tex_escape(s[end:m.start()]))
		if m.group("embedded") is not None:
			out.append(render_ryu(m.group("embedded"), profile, "embedded", wrap_embedded=True))
		elif profile.flat_pitch_command and m.group("flat") is not None:
			out.append(render_ryu(m.group("flat"), profile, "embedded"))
		elif profile.accent_label_tex and m.group("accent_label") is not None:
			out.append(profile.accent_label_tex)
		elif m.group("base") is not None:
			out.append(r"\ruby[g]{%s}{%s}" % (tex_escape(m.group("base")), tex_escape(m.group("reading"))))
		elif parenthetical and m.group("pbase") is not None:
			out.append(r"\ruby[g]{%s}{%s}" % (tex_escape(m.group("pbase")), tex_escape(m.group("preading"))))
		end = m.end()
	out.append(tex_escape(s[end:]))
	return "".join(out)

def render_jp_prose(s, profile):
	return render_jp_markup(s, profile)

def render_jp_ruby(s, profile):
	return render_jp_markup(s, profile, parenthetical=True)

def keyval_pair(k, v):
	return k + "={" + v + "}"
