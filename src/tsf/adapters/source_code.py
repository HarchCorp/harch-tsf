"""adapter-source-code — contextual cryptographic discovery in source
code (chantier 77, the Explorer-class capability of the blueprint).

NOT grep, and the difference is executable:
  1. every line is CLASSIFIED (code / import / config-literal / comment,
     with /* */ block tracking for C-style languages): an algorithm name
     in a comment is a mention (never a usage finding); in a string
     literal it is a declared configuration value; in code it is a usage;
  2. import context is tracked: 'from cryptography... import rsa' is an
     IMPORT finding on rsa, distinct from an rsa API CALL;
  3. key material is extracted where the API declares it literally
     (key_size=2048, modulusLength: 2048, AES-256-GCM);
  4. every finding carries a per-context confidence — the honest number
     for a lexical-context detector, never a false certainty;
  5. deduplication is per (file, algorithm, context, value): a file using
     sha256 three times is ONE finding with three occurrences — matching
     the engine's source-reference semantics.

Declared limits (the other half of the contract — see DOES_NOT_SEE):
no data-flow, no cross-file resolution, no dead-code elimination, no
binary files, no custom crypto wrappers resolved to their primitives.
This is a detector, so its findings are 'inferred', never 'confirmed'.
"""
import re

from tsf.adapters.base import (AdapterBase, Finding, BlockCommentTracker,
                               match_context, split_comment)

# ───────────────────────────────────────────────────────────── languages
LANG_BY_EXT = {
    ".py": "python", ".pyw": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".jsx": "javascript",
    ".java": "java", ".go": "go",
}

# ───────────────────────────────────────────────────── detector tables
# Each detector: (compiled regex, algorithm-or-None, category, confidence,
#                 extractors: dict of finding-field -> group-name|callable)
# The regex is matched against the CODE part of the line (or the full line
# for import detectors, which are anchored on import syntax). The match's
# context is then classified and the confidence adjusted.

# Python — crypto-relevant modules (import context)
PY_MODULE_ALGOS = {
    "hashlib": ("sha2", "hash-library"),
    "hmac": ("hmac", "mac-library"),
    "secrets": ("csprng", "csprng-library"),
    "cryptography": ("crypto-library", "crypto-library"),
    "Crypto": ("crypto-library", "crypto-library"),      # pycryptodome
    "Cryptodome": ("crypto-library", "crypto-library"),
    "nacl": ("crypto-library", "crypto-library"),        # PyNaCl/libsodium
}

# Names importable from cryptography.hazmat.primitives.asymmetric etc.
PY_FROM_ALGOS = {
    "rsa": ("rsa", "asymmetric"),
    "ec": ("ec", "asymmetric"),
    "ed25519": ("ed25519", "asymmetric"),
    "ed448": ("ed448", "asymmetric"),
    "padding": (None, "asymmetric"),
    "dsa": ("dsa", "asymmetric"),
    "dh": ("dh", "asymmetric"),
    "x25519": ("x25519", "asymmetric"),
    "poly1305": ("poly1305", "mac"),
    "chacha20": ("chacha20", "cipher"),
    "aes": ("aes", "cipher"),          # cryptography.hazmat.primitives.ciphers
    "des": ("3des", "cipher"),
    "serialization": (None, "crypto-io"),
}

PY_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+([A-Za-z_][\w.]*)\s+import\s+([A-Za-z_][\w\s,]*)"
    r"|import\s+([A-Za-z_][\w.,\s]*))")

PY_CODE_DETECTORS = [
    # name(key_size=N) — the literal is the evidence
    (re.compile(r"\brsa\.generate_private_key\b"), "rsa",
     "key-generation", 1.0, {}),
    (re.compile(r"\bec\.generate_private_key\b"), "ec",
     "key-generation", 1.0, {}),
    (re.compile(r"\bgenerate_private_key\b(?!\()"), None,
     "key-generation", 0.7, {}),
    (re.compile(r"\b(Ed25519|X25519)(?:PrivateKey|PublicKey)\b"),
     "ed25519", "asymmetric", 1.0, {}),
    (re.compile(r"\bhashlib\.(sha256|sha384|sha512)\s*\("), "sha2",
     "hash", 1.0, {"value": 1}),
    (re.compile(r"\bhashlib\.(sha1|md5)\s*\("), None,
     "legacy-hash", 1.0, {"_algorithm": 1}),
    (re.compile(r"\bhashlib\.(sha3_\d+|shake_\d+|blake2[bs])\s*\("), "sha3",
     "hash", 1.0, {"value": 1}),
    (re.compile(r"\bhmac\.new\s*\("), "hmac", "mac", 1.0, {}),
    (re.compile(r"\bhashlib\.(?:sha256|sha384|sha512)\b(?!\s*\()"), "sha2",
     "hash-reference", 0.8, {}),
    (re.compile(r"\bAES\.new\s*\(\s*['\"]AES-(\d+)(-\w+)?['\"]"), "aes",
     "cipher", 0.95, {"value": 0}),
    (re.compile(r"\balgorithms\.AES\b|\bAES\.MODE_\w+"), "aes",
     "cipher", 0.9, {}),
    (re.compile(r"\bSecretBox\b|\bnacl\.\w+"), "crypto-library",
     "crypto-library-usage", 0.85, {}),
    (re.compile(r"\bsecrets\.(?:token_bytes|token_hex|randbits|choice)\b"),
     "csprng", "csprng", 0.9, {}),
    (re.compile(r"\bos\.urandom\b"), "csprng", "csprng", 0.85, {}),
    (re.compile(r"\bOAEP\b|\bPSS\b"), None, "padding", 0.8,
     {"_algorithm": 0}),
]

JS_CODE_DETECTORS = [
    (re.compile(r"\bcrypto\.(?:createHash|createHmac)\s*\(\s*['\"](\w+)['\"]"),
     None, "hash", 1.0, {"_algorithm": 1}),
    (re.compile(r"\bgenerateKeyPairSync\s*\(\s*['\"](rsa|ec|ed25519|dsa)['\"]"),
     None, "key-generation", 1.0, {"_algorithm": 1}),
    (re.compile(r"\bcreateCipheriv\s*\(\s*['\"](aes-\d+-\w+)['\"]"),
     "aes", "cipher", 1.0, {"value": 1}),
    (re.compile(r"\bcreateDecipheriv\s*\(\s*['\"](aes-\d+-\w+)['\"]"),
     "aes", "cipher", 1.0, {"value": 1}),
    (re.compile(r"\bgeneratePrimeSync\b|\bmillerRabin\b"), None,
     "key-generation", 0.8, {}),
    (re.compile(r"\bcrypto\.(?:sign|verify)\s*\(\s*['\"](sha\d+)['\"]"),
     "sha2", "signature", 1.0, {"value": 1}),
]

JS_MODULE_ALGOS = {
    "crypto": ("node:crypto", "crypto-library"),
    "node:crypto": ("node:crypto", "crypto-library"),
    "jose": ("jose", "jwt-library"),
    "jsonwebtoken": ("jsonwebtoken", "jwt-library"),
    "bcrypt": ("bcrypt", "password-hash"),
    "tweetnacl": ("tweetnacl", "crypto-library"),
    "libsodium-wrappers": ("libsodium", "crypto-library"),
    "openpgp": ("openpgp", "crypto-library"),
}

JAVA_CODE_DETECTORS = [
    (re.compile(r"KeyPairGenerator\.getInstance\s*\(\s*\"(\w+)\""),
     None, "key-generation", 1.0, {"_algorithm": 1}),
    (re.compile(r"MessageDigest\.getInstance\s*\(\s*\"([\w-]+)\""),
     None, "hash", 1.0, {"_algorithm": 1}),
    (re.compile(r"Cipher\.getInstance\s*\(\s*\"([\w/]+)\""), None,
     "cipher", 0.9, {"_algorithm": 1}),
    (re.compile(r"Mac\.getInstance\s*\(\s*\"([\w-]+)\""), None,
     "mac", 0.9, {"_algorithm": 1}),
    (re.compile(r"SecureRandom\b"), "csprng", "csprng", 0.9, {}),
]

GO_CODE_DETECTORS = [
    (re.compile(r"crypto\.(?:rsa|ecdsa|ed25519|x25519)\."),
     None, "asymmetric", 0.9, {"_algorithm": 0}),
    (re.compile(r"crypto/sha\d*"), None, "hash", 0.9, {"_algorithm": 0}),
    (re.compile(r"crypto/aes"), "aes", "cipher", 0.9, {}),
    (re.compile(r"crypto/hmac"), "hmac", "mac", 0.9, {}),
    (re.compile(r"crypto/rand"), "csprng", "csprng", 0.9, {}),
]

GO_MODULE_ALGOS = {
    "crypto/rsa": ("rsa", "asymmetric"),
    "crypto/ecdsa": ("ecdsa", "asymmetric"),
    "crypto/ed25519": ("ed25519", "asymmetric"),
    "crypto/x25519": ("x25519", "asymmetric"),
    "crypto/sha256": ("sha2", "hash"),
    "crypto/sha1": ("sha1", "hash"),
    "crypto/sha512": ("sha2", "hash"),
    "crypto/aes": ("aes", "cipher"),
    "crypto/hmac": ("hmac", "mac"),
    "crypto/rand": ("csprng", "csprng"),
    "crypto/cipher": (None, "cipher"),
}

# String-literal configuration values (config-literal context, 0.7):
# JWT algorithm ids, cipher suite ids, protocol literals, named hashes.
# Chantier 78 (founder audit axis #2): compiled re.IGNORECASE — a
# declared value is written 'MD5' as often as 'md5'; case was a measured
# false-negative class. Matching stays string-context only (bare
# identifiers in code are not findings — unchanged).
LITERAL_DETECTORS = [
    (re.compile(r"\b(HS|RS|ES|PS)(256|384|512)\b", re.I), None, "jwt-alg", 0.7,
     {"_algorithm": 0, "value": 0}),
    (re.compile(r"\bAES-(\d+)-([A-Z]+)\b", re.I), "aes", "cipher-id", 0.7,
     {"value": 0}),
    (re.compile(r"\b(3DES|DES-EDE3|TRIPLE-?DES)\b", re.I), "3des",
     "cipher-id", 0.7, {}),
    (re.compile(r"\bTLSv?1\.([0-3])\b", re.I), "tls", "protocol", 0.7,
     {"value": 0}),
    (re.compile(r"\bChaCha20[- ]Poly1305\b", re.I), "chacha20", "cipher-id",
     0.7, {}),
    (re.compile(r"\b(sha-?1|md5)\b(?![\w-])", re.I), None, "legacy-hash-id",
     0.7, {"_algorithm": 1}),
    (re.compile(r"\b(sha-?256|sha-?384|sha-?512)\b", re.I), "sha2",
     "hash-id", 0.7, {}),
]

# key-size literals near the call, per language: (regex, group)
KEY_SIZE_PATTERNS = [
    re.compile(r"key_size\s*=\s*(\d+)"),                       # python
    re.compile(r"modulusLength\s*:\s*(\d+)"),                  # js/ts
    re.compile(r"keysize\s*[:=]\s*(\d+)", re.I),               # java-ish
    re.compile(r"\b(\d{4,5})\s*bit\b"),                        # go/docs-ish
]

# comment-only mentions are counted for coverage honesty, never
# recorded as usage findings (the no-grep rule, executable)
MENTION_RE = re.compile(
    r"\b(rsa|rsa-\d+|ec|ecdsa|ed25519|x25519|dsa|dh|aes|3des|des|md5|sha-?1|"
    r"sha-?256|sha-?384|sha-?512|sha3|hmac|ml-?kem|ml-?dsa|kyber|dilithium|"
    r"chacha20|poly1305|tls\s*1[.|]?[0-3]|ssl\s*3|quantum)\b", re.I)


def _norm_algo(raw):
    """Normalize an extracted algorithm token to the engine vocabulary."""
    if raw is None:
        return None
    t = raw.strip().lower()
    aliases = {
        "sha256": "sha2", "sha384": "sha2", "sha512": "sha2",
        "sha-256": "sha2", "sha-384": "sha2", "sha-512": "sha2",
        "sha-1": "sha1", "sha1": "sha1", "md5": "md5",
        "rsa": "rsa", "ec": "ec", "ecdsa": "ecdsa", "dsa": "dsa",
        "ed25519": "ed25519", "ed448": "ed448", "x25519": "x25519",
        "aes": "aes", "3des": "3des", "des-ede3": "3des",
        "csprng": "csprng", "hmac": "hmac", "sha3": "sha3",
        "hs256": "hmac-sha2 (jwt hs256)", "hs384": "hmac-sha2 (jwt hs384)",
        "hs512": "hmac-sha2 (jwt hs512)",
        "rs256": "rsa-sha2 (jwt rs256)", "rs384": "rsa-sha2 (jwt rs384)",
        "rs512": "rsa-sha2 (jwt rs512)",
        "es256": "ecdsa-sha2 (jwt es256)", "es384": "ecdsa-sha2 (jwt es384)",
        "es512": "ecdsa-sha2 (jwt es512)",
        "ps256": "rsa-pss-sha2 (jwt ps256)",
        "ps384": "rsa-pss-sha2 (jwt ps384)",
        "ps512": "rsa-pss-sha2 (jwt ps512)",
        "node:crypto": "node:crypto", "jose": "jose",
        "jsonwebtoken": "jsonwebtoken", "bcrypt": "bcrypt",
        "tweetnacl": "tweetnacl", "libsodium": "libsodium",
        "openpgp": "openpgp", "tls": "tls",
        "chacha20": "chacha20", "crypto-library": "crypto-library",
    }
    return aliases.get(t, t or None)


class SourceCodeAdapter(AdapterBase):
    ID = "adapter-source-code"
    KIND = "source-code"
    VERSION = "adapter-source-code-1.1.0"
    # 1.1.0 (chantier 78, founder audit axis #2 — measured fixes on the
    # tricky fixtures): literal detectors now match case-insensitively
    # ('MD5' as a declared value was missed), and hashlib.sha384 as a
    # reference (no call) joins sha256/sha512 in the reference detector.
    # Results changed => version changed (the reproducibility rule).
    FORMATS = tuple(".%s" % e for e in
                    ("py pyw js mjs cjs ts tsx jsx java go".split()))
    LANGUAGES = ("python", "javascript", "typescript", "java", "go")
    FINDING_STATE = "inferred"
    SOURCE_TYPE = "source-code-analysis"
    METHOD = "lexical-context-analysis-v1"

    SEES = (
        {"capability": "crypto-api-calls",
         "detail": "Algorithm-specific API calls with the enclosing line as "
                   "snippet: rsa.generate_private_key(...), crypto.createHmac('sha256', ...), "
                   "KeyPairGenerator.getInstance(\"RSA\")..."},
        {"capability": "crypto-imports",
         "detail": "Imports/requires of crypto-relevant modules (hashlib, cryptography, "
                   "nacl, node:crypto, jose, crypto/rsa in Go) — distinct from usage."},
        {"capability": "context-classification",
         "detail": "Every hit is classified code / import / config-literal / comment: "
                   "mentions in comments are NOT usage findings (the no-grep rule)."},
        {"capability": "literal-parameters",
         "detail": "Key sizes and algorithm ids declared literally at the call site "
                   "(key_size=2048, modulusLength, 'AES-256-GCM', 'RS256')."},
        {"capability": "confidence-per-finding",
         "detail": "Each finding carries the detector's confidence for its context class."},
    )
    DOES_NOT_SEE = (
        {"limitation": "no-dataflow",
         "detail": "No taint/data-flow analysis: whether the key generated reaches a "
                   "long-term store is not determined here."},
        {"limitation": "no-cross-file-resolution",
         "detail": "Custom wrappers and aliased imports are not resolved to their "
                   "primitives; a file's own names only."},
        {"limitation": "no-dead-code-elimination",
         "detail": "Code behind a false branch is indistinguishable from live code."},
        {"limitation": "no-semantics",
         "detail": "No semantic understanding of intent; this is a lexical-context "
                   "detector, and its findings are 'inferred', never 'confirmed'."},
        {"limitation": "no-binaries-no-generated",
         "detail": "Binary files and files >2 MiB are skipped (declared in coverage "
                   "with the reason); vendored/generated code is not filtered out "
                   "separately."},
        {"limitation": "languages-bounded",
         "detail": "python, javascript, typescript, java, go only — the extension gate."},
    )

    # ------------------------------------------------------------------ run
    def _scan(self, path, text):
        ext = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
        lang = LANG_BY_EXT.get(ext)
        if lang is None:
            return []
        block = BlockCommentTracker()
        lines = text.splitlines()
        findings, mentions = [], 0
        for lineno, line in enumerate(lines, 1):
            if lang == "python":
                code, comment = split_comment(line, "python")
            else:
                code, comment, _ = block.classify(line)
            if not code.strip():
                # pure comment / blank: still check for algorithm mentions
                # so the count is honest, but never a finding.
                if self._has_mention(line):
                    mentions += 1
                continue
            # imports first (anchored on import syntax — code context)
            if lang in ("python",):
                for f in self._python_imports(path, lineno, line, code):
                    findings.append(f)
            elif lang in ("javascript", "typescript"):
                for f in self._js_imports(path, lineno, line, code):
                    findings.append(f)
            elif lang == "go":
                for f in self._go_imports(path, lineno, line, code):
                    findings.append(f)
            # code detectors against the code part; key-size literals
            # may sit on the following lines (js object continuation) —
            # a bounded 3-line lookahead window, still literal evidence
            window = "\n".join(lines[lineno - 1:lineno + 2])
            dets = {"python": PY_CODE_DETECTORS,
                    "javascript": JS_CODE_DETECTORS,
                    "typescript": JS_CODE_DETECTORS,
                    "java": JAVA_CODE_DETECTORS,
                    "go": GO_CODE_DETECTORS}[lang]
            for f in self._code_findings(path, lineno, lang, code, comment,
                                        dets, window):
                findings.append(f)
        # accumulate across files (run() resets at start)
        self._last_mentions = getattr(self, "_last_mentions", 0) + mentions
        return findings

    # ------------------------------------------------------------- imports
    def _python_imports(self, path, lineno, line, code):
        m = PY_IMPORT_RE.match(code)
        if not m:
            return []
        out = []
        if m.group(1):  # from X import a, b
            module = m.group(1).split(".")[0]
            if module in PY_MODULE_ALGOS:
                algo, cat = PY_MODULE_ALGOS[module]
                out.append(self._finding(
                    path, lineno, line, _norm_algo(algo) if algo else None,
                    cat, "import", 0.6, value=module,
                    language="python", snippet=line.strip()))
            for name in [n.strip() for n in m.group(2).split(",") if n.strip()]:
                if name in PY_FROM_ALGOS:
                    algo, cat = PY_FROM_ALGOS[name]
                    out.append(self._finding(
                        path, lineno, line, _norm_algo(algo) if algo else None,
                        cat, "import", 0.7, value=m.group(1) + ":" + name,
                        language="python", snippet=line.strip()))
        else:  # import a, b, c
            for mod in [x.strip().split(".")[0]
                        for x in m.group(3).split(",") if x.strip()]:
                if mod in PY_MODULE_ALGOS:
                    algo, cat = PY_MODULE_ALGOS[mod]
                    out.append(self._finding(
                        path, lineno, line, _norm_algo(algo) if algo else None,
                        cat, "import", 0.6, value=mod,
                        language="python", snippet=line.strip()))
        return out

    def _js_imports(self, path, lineno, line, code):
        m = re.search(r"require\s*\(\s*['\"]([\w:/-]+)['\"]\s*\)", code)
        if not m:
            m = re.search(r"from\s+['\"]([\w:/-]+)['\"]", code)
        if not m:
            return []
        mod = m.group(1)
        if mod in JS_MODULE_ALGOS:
            algo, cat = JS_MODULE_ALGOS[mod]
            return [self._finding(path, lineno, line, algo, cat, "import",
                                   0.8, value=mod,
                                   language="javascript",
                                   snippet=line.strip())]
        return []

    def _go_imports(self, path, lineno, line, code):
        m = re.search(r"\"(crypto/[\w]+)\"", code)
        if not m:
            return []
        mod = m.group(1)
        if mod in GO_MODULE_ALGOS:
            algo, cat = GO_MODULE_ALGOS[mod]
            return [self._finding(path, lineno, line, algo, cat, "import",
                                   0.85, value=mod, language="go",
                                   snippet=line.strip())]
        return []

    # ------------------------------------------------------------ detectors
    def _code_findings(self, path, lineno, lang, code, comment, detectors,
                       window=None):
        out = []
        for rx, algo, category, conf, extractors in detectors:
            for m in rx.finditer(code):
                ctx = match_context(m.start(), code, comment, lang)
                if ctx == "comment":
                    continue  # a mention — never a finding
                f_algo, f_val = algo, None
                if "_algorithm" in extractors:
                    f_algo = _norm_algo(m.group(extractors["_algorithm"]))
                if "value" in extractors:
                    f_val = m.group(extractors["value"])
                if algo is None and f_algo is None and "_algorithm" not in extractors:
                    continue
                key_size = self._key_size(window if window is not None else code)
                c_conf = conf if ctx == "code" else round(conf * 0.7, 2)
                out.append(self._finding(
                    path, lineno, code, f_algo or algo, category, ctx,
                    c_conf, value=f_val, language=lang,
                    key_size=key_size))
                break  # one finding per detector per line
        # config-literal detectors on the whole line (they live in strings)
        for rx, algo, category, conf, extractors in LITERAL_DETECTORS:
            for m in rx.finditer(code):
                if match_context(m.start(), code, comment, lang) != "config-literal":
                    continue
                f_algo, f_val = algo, None
                if "_algorithm" in extractors:
                    f_algo = _norm_algo(m.group(extractors["_algorithm"]))
                if "value" in extractors:
                    f_val = m.group(extractors["value"])
                out.append(self._finding(
                    path, lineno, code, f_algo or algo, category,
                    "config-literal", conf, value=f_val, language=lang))
                break
        return out

    def _key_size(self, code):
        for rx in KEY_SIZE_PATTERNS:
            m = rx.search(code)
            if m:
                try:
                    return int(m.group(1))
                except (ValueError, IndexError):
                    continue
        return None

    @staticmethod
    def _has_mention(line):
        """A comment/blank line mentioning an algorithm — counted for
        coverage honesty, never a usage finding."""
        if MENTION_RE.search(line):
            return True
        for rx, _algo, _cat, _c, _e in LITERAL_DETECTORS:
            if rx.search(line):
                return True
        return False

    # ------------------------------------------------------------Finding
    def _finding(self, path, lineno, line, algo, category, ctx, conf,
                 value=None, language=None, key_size=None, snippet=None):
        return Finding(
            adapter_id=self.ID, file=path, line=lineno,
            algorithm=algo, category=category, context=ctx, confidence=conf,
            language=language or LANG_BY_EXT.get(
                "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""),
            value=value, key_size=key_size,
            snippet=(snippet or line).strip()[:200])
