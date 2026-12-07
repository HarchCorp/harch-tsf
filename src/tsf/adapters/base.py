"""AdapterBase — the declared-source contract every chantier 77 adapter
implements (discovery-adapter-1.0.0).

An adapter is its DECLARATION plus a deterministic run() over real bytes:

  declaration() -> dict  validating against discovery-adapter-1.0.0
                        (kind, version, input formats, sees, does_not_see,
                         finding_state, provenance stamp)
  accepts(path) -> bool input-format gate
  run(files)     -> list[Finding]  deterministic, content-only

The Finding shape (normalized across all adapters, preserved verbatim as
run evidence):

  adapter_id, file, line, snippet, algorithm, category, context,
  language, confidence, value, key_size, curve, extras

Context vocabulary (source-code adapter):
  code          — inside actual code (not comment, not string literal)
  import        — an import / require of a crypto-relevant module
  config-literal — inside a string literal (a declared configuration value)
  mention       — inside a comment: a MENTION, never recorded as a usage
                  finding (counted in coverage; the founding no-grep rule
                  made executable)
Context vocabulary (config adapters): directive. Lockfiles: dependency.
"""
import re


class Finding(dict):
    """A normalized adapter finding — a dict with required keys, kept as
    a plain dict so it serializes verbatim into evidence."""

    REQUIRED = ("adapter_id", "file", "line", "algorithm", "category",
                "context", "confidence")

    def __init__(self, **kw):
        missing = [k for k in self.REQUIRED if k not in kw]
        if missing:
            raise ValueError("finding missing keys: %s" % missing)
        kw.setdefault("language", None)
        kw.setdefault("snippet", "")
        kw.setdefault("value", None)
        kw.setdefault("key_size", None)
        kw.setdefault("curve", None)
        kw.setdefault("extras", None)
        super().__init__(**kw)

    @property
    def sort_key(self):
        return (self["file"], self["line"], str(self["algorithm"]),
                self["context"], str(self["value"] or ""))


class AdapterBase:
    """Base class: subclasses define the declaration constants and
    implement _scan(path, text) -> list[Finding]. run() handles
    determinism (sorted output) and skipped-file accounting."""

    ID = "adapter-base"
    KIND = "generic-config"
    VERSION = "adapter-base-1.0.0"
    FORMATS = ()
    LANGUAGES = ()
    SEES = ()
    DOES_NOT_SEE = ()
    FINDING_STATE = "declared"
    SOURCE_TYPE = "file-scan"
    METHOD = "adapter-base"
    MAX_FILE_BYTES = 2 * 1024 * 1024  # declared limit: files above are skipped

    # ------------------------------------------------------------ declaration
    def declaration(self):
        """The discovery-adapter-1.0.0 document (validated by callers)."""
        if not self.DOES_NOT_SEE:
            raise ValueError(
                "%s declares no limits — an adapter without at least one "
                "declared limit is INVALID by contract (chantier 77 "
                "founding rule)" % self.ID)
        return {
            "id": self.ID,
            "kind": self.KIND,
            "version": self.VERSION,
            "input": {
                "formats": list(self.FORMATS),
                **({"languages": list(self.LANGUAGES)}
                   if self.LANGUAGES else {}),
            },
            "sees": [dict(s) for s in self.SEES],
            "does_not_see": [dict(s) for s in self.DOES_NOT_SEE],
            "finding_state": self.FINDING_STATE,
            "provenance": {"source_type": self.SOURCE_TYPE,
                           "method": self.METHOD},
        }

    # ----------------------------------------------------------------- input
    def accepts(self, path):
        """Input-format gate: does this adapter consider this path?"""
        name = path.rsplit("/", 1)[-1].lower()
        for fmt in self.FORMATS:
            if fmt.startswith("."):
                if name.endswith(fmt):
                    return True
            elif name == fmt or name.endswith("." + fmt):
                return True
        return False

    # ------------------------------------------------------------------ run
    def run(self, files):
        """files: {path: bytes}. Deterministic output (sorted by
        Finding.sort_key). Unreadable / oversize / binary inputs are NOT
        silent: they are returned in run_report['skipped'] with reasons.
        Comment-only algorithm mentions (source-code) are accumulated in
        _last_mentions — counted for coverage honesty, never findings.
        Returns (findings, run_report)."""
        self._last_mentions = 0
        findings, skipped = [], []
        for path in sorted(files):
            raw = files[path]
            if len(raw) > self.MAX_FILE_BYTES:
                skipped.append({"path": path, "reason": "oversize"})
                continue
            if b"\x00" in raw[:4096]:
                skipped.append({"path": path, "reason": "binary"})
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                skipped.append({"path": path, "reason": "not-utf8"})
                continue
            findings.extend(self._scan(path, text))
        findings.sort(key=lambda f: f.sort_key)
        report = {"adapter_id": self.ID, "version": self.VERSION,
                  "files": len(files), "skipped": skipped,
                  "findings": len(findings)}
        return findings, report

    def _scan(self, path, text):  # pragma: no cover — subclass contract
        raise NotImplementedError


# ─────────────────────────────────────────────────────────────────────────
# Shared line-classification helpers (used by source_code; simple enough
# to live here so the classification rules are ONE place, versioned).
# ─────────────────────────────────────────────────────────────────────────

def split_comment(line, lang):
    """Return (code_part, comment_part) for ONE line. Handles the
    line-comment markers of the supported languages; string literals are
    protected (a '#' or '//' inside quotes is not a comment). Block
    comments are handled at file level by BlockCommentTracker."""
    marker = "#" if lang == "python" else "//"
    in_str = None
    prev = ""
    for i, ch in enumerate(line):
        if in_str:
            if ch == in_str and prev != "\\":
                in_str = None
        elif ch in "\"'":
            in_str = ch
        elif line.startswith(marker, i) and (
                lang != "python" or prev != "\\"):
            return line[:i], line[i:]
        prev = ch
    return line, ""


def string_spans(line):
    """[(start, end)] of string-literal spans in a code line (single-line
    literals; multi-line literals are a declared limit). Used to classify
    matches found inside strings as config-literals, not code usage."""
    spans, in_str, start, prev = [], None, 0, ""
    for i, ch in enumerate(line):
        if in_str:
            if ch == in_str and prev != "\\":
                spans.append((start, i + 1))
                in_str = None
        elif ch in "\"'":
            in_str, start = ch, i
        prev = ch
    return spans


class BlockCommentTracker:
    """File-level /* ... */ state for the C-style languages (js/ts/java).
    A line fully inside a block comment is comment context; the same
    algorithm mention inside it is a mention, never a usage finding."""

    def __init__(self):
        self.in_block = False

    def classify(self, line):
        """Returns (code_line, comment_line, in_block_after)."""
        if self.in_block:
            end = line.find("*/")
            if end == -1:
                return "", line, True
            self.in_block = False
            rest = line[end + 2:]
            code, comment = split_comment(rest, "js")
            return rest, line[:end + 2] + " " + comment, False
        start = line.find("/*")
        if start != -1:
            end = line.find("*/", start + 2)
            if end == -1:
                self.in_block = True
                return line[:start], line[start:], True
            inner = line[start:end + 2]
            rest = line[end + 2:]
            code, comment = split_comment(rest, "js")
            return line[:start] + " " + rest, inner + " " + comment, False
        code, comment = split_comment(line, "js")
        return code, comment, False


def match_context(match_start, code, comment, lang):
    """Classify a match at `match_start` within a line already split into
    (code, comment): 'comment' if the offset lands in the comment part or
    a block-comment line; 'config-literal' if inside a string span;
    'code' otherwise."""
    if match_start >= len(code):
        return "comment"
    for s, e in string_spans(code):
        if s <= match_start < e:
            return "config-literal"
    return "code"
