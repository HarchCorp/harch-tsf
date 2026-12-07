"""adapter-ssh-config — DECLARED SSH configuration as a discovery source
(chantier 77).

Parses sshd_config / ssh_config crypto directives (OpenSSH): Ciphers,
MACs, KexAlgorithms, HostKeyAlgorithms, PubkeyAcceptedAlgorithms,
CASignatureAlgorithms, HostKey, RekeyLimit. Values are recorded verbatim,
token by token, with the line as snippet — state 'declared' (the file is
authored by the client's operations).

The distinction this adapter enforces (the chantier's founding rule): a
DECLARED sshd cipher list is not a live SSH handshake — the engine's ssh
collector (ssh-keyscan, wire-format SPKI) is the live-side source. Two
provenances, two facts, never conflated.
"""
import re

from tsf.adapters.base import AdapterBase, Finding

# crypto-relevant sshd/ssh directives: (name, regex, value-kind)
SSH_DIRECTIVES = [
    ("Ciphers", re.compile(r"^\s*Ciphers\s+(.+)$", re.I), "cipher-list"),
    ("MACs", re.compile(r"^\s*MACs\s+(.+)$", re.I), "mac-list"),
    ("KexAlgorithms",
     re.compile(r"^\s*KexAlgorithms\s+(.+)$", re.I), "kex-list"),
    ("HostKeyAlgorithms",
     re.compile(r"^\s*HostKeyAlgorithms\s+(.+)$", re.I), "hostkey-alg-list"),
    ("PubkeyAcceptedAlgorithms",
     re.compile(r"^\s*PubkeyAccepted(?:KeyTypes|Algorithms)\s+(.+)$", re.I),
     "pubkey-alg-list"),
    ("CASignatureAlgorithms",
     re.compile(r"^\s*CASignatureAlgorithms\s+(.+)$", re.I),
     "ca-sig-alg-list"),
    ("HostKey", re.compile(r"^\s*HostKey\s+(\S+)$", re.I), "key-file-ref"),
    ("RekeyLimit", re.compile(r"^\s*RekeyLimit\s+(.+)$", re.I), "rekey"),
]

# value tokens that are crypto algorithm identifiers vs opaque paths
KEY_FILE_EXT = (".key", "_key", "-key", "ssh_host_")


class SSHConfigAdapter(AdapterBase):
    ID = "adapter-ssh-config"
    KIND = "ssh-config"
    VERSION = "adapter-ssh-config-1.0.0"
    FORMATS = ("sshd_config", "ssh_config", "sshd_config.d", ".sshconf")
    FINDING_STATE = "declared"
    SOURCE_TYPE = "file-scan"
    METHOD = "ssh-directive-parse-v1"

    SEES = (
        {"capability": "declared-cipher-list",
         "detail": "The Ciphers directive, token by token, verbatim."},
        {"capability": "declared-mac-list",
         "detail": "MACs directive tokens (hmac-sha2-256-etm@openssh.com, ...)."},
        {"capability": "declared-kex-list",
         "detail": "KexAlgorithms tokens (curve25519-sha256, ecdh-sha2-nistp256, ...)."},
        {"capability": "declared-hostkey-algorithms",
         "detail": "HostKeyAlgorithms / PubkeyAcceptedAlgorithms / "
                    "CASignatureAlgorithms tokens."},
        {"capability": "hostkey-file-references",
         "detail": "HostKey file paths — where the daemon declares its key files."},
    )
    DOES_NOT_SEE = (
        {"limitation": "declared-not-live",
         "detail": "This is the DECLARED sshd configuration. What the daemon "
                   "actually offers on the wire is a live scan (engine ssh "
                   "collector, ssh-keyscan SPKI fingerprints) — defaults "
                   "apply for absent directives, and the running daemon may "
                   "differ from the file."},
        {"limitation": "referenced-key-files-not-read",
         "detail": "HostKey paths are declarations; reading the key files is "
                   "the certfile collector's job when separately authorized."},
        {"limitation": "no-include-resolution",
         "detail": "Include directives are not followed (sshd_config.d/* is "
                   "invisible unless separately in scope)."},
        {"limitation": "match-blocks-flattened",
         "detail": "Match/Per-connection conditional blocks are parsed as flat "
                   "directives — context of the Match condition is not carried."},
        {"limitation": "openssh-only",
         "detail": "OpenSSH directive vocabulary only; PuTTY/agent configs and "
                   "SSH libraries in code are other sources."},
    )

    def accepts(self, path):
        name = path.rsplit("/", 1)[-1]
        return name in ("sshd_config", "ssh_config") or name.endswith(
            ".sshconf")

    def _scan(self, path, text):
        findings = []
        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            for name, rx, kind in SSH_DIRECTIVES:
                m = rx.match(line)
                if not m:
                    continue
                raw = m.group(1).strip()
                if kind == "key-file-ref":
                    findings.append(Finding(
                        adapter_id=self.ID, file=path, line=lineno,
                        algorithm=None, category="hostkey-file-ref",
                        context="directive", confidence=1.0, value=raw,
                        language="openssh", snippet=stripped[:200]))
                    break
                if kind == "rekey":
                    findings.append(Finding(
                        adapter_id=self.ID, file=path, line=lineno,
                        algorithm=None, category="rekey-limit",
                        context="directive", confidence=1.0, value=raw,
                        language="openssh", snippet=stripped[:200]))
                    break
                for tok in [t for t in re.split(r"[,\s]+", raw) if t]:
                    findings.append(Finding(
                        adapter_id=self.ID, file=path, line=lineno,
                        algorithm=self._algo_of(tok, kind),
                        category=kind, context="directive", confidence=1.0,
                        value=tok, language="openssh",
                        snippet=stripped[:200]))
                break
        return findings

    @staticmethod
    def _algo_of(token, kind):
        t = token.lower()
        if "chacha20" in t:
            return "chacha20-poly1305"
        if "aes" in t:
            return "aes"
        if "3des" in t or "des" in t:
            return "3des"
        if "hmac-sha2" in t:
            return "hmac-sha2"
        if "hmac-sha1" in t:
            return "hmac-sha1"
        if "hmac-md5" in t:
            return "hmac-md5"
        if "curve25519" in t:
            return "curve25519"
        if "ecdh" in t or "ecdsa" in t:
            return "ecdsa"
        if "rsa" in t:
            return "rsa"
        if "ed25519" in t or "ed448" in t:
            return "ed25519"
        if "dh-" in t or "diffie" in t:
            return "diffie-hellman"
        if "gss-" in t:
            return "gss"
        return kind
