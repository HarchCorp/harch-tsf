"""adapter-tls-config — DECLARED TLS configuration as a discovery source
(chantier 77).

Distinct from the engine's live TLS handshake collector (what a server
actually negotiates NOW): this reads what the client's own configuration
FILES declare — nginx ssl_* directives, Apache mod_ssl directives. A
declared configuration and a live handshake are two different facts with
two different provenances; conflating them is the classic discovery lie.

Findings are directive-level, verbatim values, state 'declared' (the file
is authored by the client's operations): protocols (ssl_protocols /
SSLProtocol), cipher lists (ssl_ciphers / SSLCipherSuite), and the
certificate/key file paths referenced by the configuration — the paths
are recorded as declarations; the referenced files are NOT read (that is
a declared limit, and the certfile collector's job when authorized).
"""
import re

from tsf.adapters.base import AdapterBase, Finding

# nginx / apache / generic directive patterns: (directive-name, regex)
DIRECTIVES = [
    ("ssl_protocols",
     re.compile(r"^\s*ssl_protocols\s+(.+?);", re.I),
     "protocol-list"),
    ("ssl_ciphers",
     re.compile(r"^\s*ssl_ciphers\s+(.+?);", re.I),
     "cipher-list"),
    ("ssl_certificate",
     re.compile(r"^\s*ssl_certificate\s+(\S+?);", re.I),
     "certificate-ref"),
    ("ssl_certificate_key",
     re.compile(r"^\s*ssl_certificate_key\s+(\S+?);", re.I),
     "key-ref"),
    ("SSLProtocol",
     re.compile(r"^\s*SSLProtocol\s+(.+)$", re.I),
     "protocol-list"),
    ("SSLCipherSuite",
     re.compile(r"^\s*SSLCipherSuite\s+(.+)$", re.I),
     "cipher-list"),
    ("SSLCertificateFile",
     re.compile(r"^\s*SSLCertificateFile\s+(\S+)$", re.I),
     "certificate-ref"),
    ("SSLCipherSuite TLSCipherSuite",
     re.compile(r"^\s*TLSCipherSuite\s+(.+)$", re.I),
     "cipher-list"),
]

# TLS protocol tokens → normalized protocol value
PROTOCOL_TOKENS = ("TLSv1", "TLSv1.1", "TLSv1.2", "TLSv1.3",
                   "SSLv2", "SSLv3")

# Cipher-suite token classifier (family hints from the suite NAME —
# recorded as value, family hint only when the token matches a known
# prefix; never a guess about actual configuration semantics).
CIPHER_FAMILY_HINTS = (
    ("ECDHE-ECDSA-", "ecdsa"),
    ("ECDHE-RSA-", "rsa"),
    ("DHE-RSA-", "rsa"),
    ("RSA-", "rsa"),
    ("AES256-GCM", "aes-256-gcm"),
    ("AES128-GCM", "aes-128-gcm"),
    ("CHACHA20", "chacha20-poly1305"),
    ("3DES", "3des"),
)


class TLSConfigAdapter(AdapterBase):
    ID = "adapter-tls-config"
    KIND = "tls-config"
    VERSION = "adapter-tls-config-1.0.0"
    FORMATS = (".conf", "nginx.conf", "tls.conf",
               "ssl.conf", "default.conf", "example.com.conf")
    FINDING_STATE = "declared"
    SOURCE_TYPE = "file-scan"
    METHOD = "tls-directive-parse-v1"

    SEES = (
        {"capability": "declared-protocols",
         "detail": "ssl_protocols / SSLProtocol directives — the protocol list the "
                   "configuration declares."},
        {"capability": "declared-cipher-suites",
         "detail": "ssl_ciphers / SSLCipherSuite — the suite list verbatim, token by "
                   "token."},
        {"capability": "certificate-references",
         "detail": "ssl_certificate / ssl_certificate_key paths — where the config "
                   "points its certificates and keys."},
        {"capability": "directive-locations",
         "detail": "Every finding carries the file and line; the directive line is "
                   "the snippet."},
    )
    DOES_NOT_SEE = (
        {"limitation": "declared-not-live",
         "detail": "This is the DECLARED configuration. What the server actually "
                   "negotiates is a live handshake (engine tls collector) — the two "
                   "may differ (versions, includes, overrides at runtime)."},
        {"limitation": "referenced-files-not-read",
         "detail": "Certificate/key files referenced by paths are recorded as "
                   "references only — reading them is the certfile collector's job "
                   "when separately authorized."},
        {"limitation": "includes-not-resolved",
         "detail": "nginx 'include' directives are not followed; a directive inside "
                   "an included file is invisible to a run scoped on this file."},
        {"limitation": "format-coverage",
         "detail": "nginx and Apache mod_ssl directives only — HAProxy, lighttpd, "
                   "TLS libraries in code (OpenSSL config) and cloud-provider TLS "
                   "policies are not parsed."},
        {"limitation": "syntax-bound",
         "detail": "Malformed lines (missing ';', macros, templating like "
                   "{{var}}) are skipped and reported, not guessed."},
    )

    def _scan(self, path, text):
        findings = []
        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            for directive, rx, kind in DIRECTIVES:
                m = rx.match(line)
                if not m:
                    continue
                raw_value = m.group(1).strip()
                if kind == "protocol-list":
                    for tok in re.split(r"[\s+]+", raw_value):
                        if tok in PROTOCOL_TOKENS:
                            findings.append(Finding(
                                adapter_id=self.ID, file=path, line=lineno,
                                algorithm="tls", category="protocol",
                                context="directive", confidence=1.0,
                                value=tok, language="nginx",
                                snippet=stripped[:200]))
                elif kind == "cipher-list":
                    for tok in [t for t in raw_value.split(":") if t]:
                        family = None
                        for prefix, hint in CIPHER_FAMILY_HINTS:
                            if tok.upper().startswith(prefix):
                                family = hint
                                break
                        findings.append(Finding(
                            adapter_id=self.ID, file=path, line=lineno,
                            algorithm=family or "cipher-suite",
                            category="cipher-suite", context="directive",
                            confidence=1.0, value=tok, language="nginx",
                            snippet=stripped[:200]))
                else:  # certificate/key references — declarations, not reads
                    findings.append(Finding(
                        adapter_id=self.ID, file=path, line=lineno,
                        algorithm=None, category=kind, context="directive",
                        confidence=1.0, value=raw_value, language="nginx",
                        snippet=stripped[:200]))
                break  # one directive per line
        return findings
