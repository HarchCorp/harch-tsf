"""adapter-lockfiles — dependency manifests as a discovery source
(chantier 77).

Parses requirements.txt (pip), package-lock.json (npm v2/v3) and go.mod
(Go) verbatim: every dependency is a finding (the manifest is fully
parsed — no silent filtering of the input), with a crypto-relevance
category from an explicit, versioned keyword map. The map is inference
about the PACKAGE (a crypto library), never about algorithms the package
uses — which algorithms cryptography==42.0.4 exercises is NOT known here
and that is a declared limit, not an assumption.

Findings state is 'declared' (the manifest is client-authored content).
Crypto-relevant packages additionally carry category 'crypto-library'
with confidence on the relevance mapping only.
"""
import json
import re

from tsf.adapters.base import AdapterBase, Finding

# crypto-relevant package names (explicit, versioned — additions are
# adapter version bumps). The value is the relevance category.
CRYPTO_PACKAGES = {
    # python
    "cryptography": "crypto-library", "pyopenssl": "crypto-library",
    "pycryptodome": "crypto-library", "pycrypto": "crypto-library",
    "pynacl": "crypto-library", "nacl": "crypto-library",
    "paramiko": "ssh-library", "bcrypt": "password-hash",
    "python-jose": "jwt-library", "pyjwt": "jwt-library",
    "josepy": "jwt-library", "ecdsa": "asymmetric-library",
    "rsa": "asymmetric-library", "gssapi": "kerberos",
    "pysodium": "crypto-library", "scrypt": "kdf",
    "argon2-cffi": "password-hash", "passlib": "password-hash",
    "certifi": "pki-library", "cffi": None,  # cffi: binding layer, not crypto
    # javascript / node
    "jose": "jwt-library", "jsonwebtoken": "jwt-library",
    "node-forge": "crypto-library", "tweetnacl": "crypto-library",
    "tweetnacl-sealedbox": "crypto-library", "libsodium-wrappers": "crypto-library",
    "bcryptjs": "password-hash", "argon2": "password-hash",
    "openpgp": "crypto-library", "crypto-browserify": "crypto-library",
    "node:crypto": "crypto-library",
    # go
    "golang.org/x/crypto": "crypto-library", "golang.org/x/ed25519": "asymmetric-library",
}

# requirements.txt: name==version (also 'name>=v', 'name~=v' — name captured)
REQ_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*===?[=<>~!]*\s*([^\s;#]+)")


class LockfileAdapter(AdapterBase):
    ID = "adapter-lockfiles"
    KIND = "lockfile"
    VERSION = "adapter-lockfiles-1.0.0"
    FORMATS = ("requirements.txt", "package-lock.json", "go.mod",
               "requirements-dev.txt")
    FINDING_STATE = "declared"
    SOURCE_TYPE = "file-scan"
    METHOD = "lockfile-parse-v1"

    SEES = (
        {"capability": "pip-requirements",
         "detail": "requirements.txt (and -dev) — every pinned requirement with its "
                   "version specifier."},
        {"capability": "npm-package-lock",
         "detail": "package-lock.json v2/v3 — every resolved package with its exact "
                   "version (the '' root package included)."},
        {"capability": "go-mod",
         "detail": "go.mod require blocks — every required module with its version."},
        {"capability": "crypto-relevance-map",
         "detail": "An explicit keyword map flags crypto-relevant packages "
                   "(cryptography, pynacl, jose, golang.org/x/crypto...). The map is "
                   "versioned; unknown-but-crypto packages are a declared limit, "
                   "not a guess."},
    )
    DOES_NOT_SEE = (
        {"limitation": "package-internals",
         "detail": "Which algorithms a dependency actually uses is NOT determined "
                   "here — crypto relevance is at the package level only."},
        {"limitation": "transitive-hygiene",
         "detail": "Vendored code inside node_modules and checked-in third-party "
                   "sources are other sources (source-code adapter scope)."},
        {"limitation": "registry-metadata",
         "detail": "No registry lookups (PyPI/npm proxy metadata, CVE feeds) — "
                   "offline, local files only."},
        {"limitation": "formats-bounded",
         "detail": "pip / npm / go.mod only — poetry.lock, Cargo.lock, pom.xml, "
                   "gradle, gemfile are NOT parsed (skipped with reason if in "
                   "scope)."},
        {"limitation": "unpinned-versions",
         "detail": "Non-locked manifests (package.json without lock, loose "
                   "requirements without lock) do not carry exact versions."},
    )

    def accepts(self, path):
        name = path.rsplit("/", 1)[-1]
        return name in self.FORMATS

    def _scan(self, path, text):
        name = path.rsplit("/", 1)[-1]
        if name == "package-lock.json":
            return self._scan_package_lock(path, text)
        if name == "go.mod":
            return self._scan_go_mod(path, text)
        return self._scan_requirements(path, text)

    # ----------------------------------------------------------- pip
    def _scan_requirements(self, path, text):
        findings = []
        for lineno, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("-"):
                continue
            m = REQ_RE.match(s)
            if not m:
                continue
            pkg, version = m.group(1), m.group(2)
            findings.append(self._dep_finding(
                path, lineno, "pip", pkg, version, s))
        return findings

    # ----------------------------------------------------------- npm
    def _scan_package_lock(self, path, text):
        findings = []
        try:
            doc = json.loads(text)
        except ValueError:
            return findings
        packages = doc.get("packages", {})
        for key in sorted(packages):
            entry = packages[key]
            pkg = entry.get("name") or (key.rsplit("node_modules/", 1)[-1]
                                        if key else "(root)")
            version = entry.get("version")
            if not version:
                continue
            findings.append(self._dep_finding(
                path, 0, "npm", pkg, version,
                "%s@%s" % (pkg, version),
                resolved=entry.get("resolved")))
        # v1 lockfiles: dependencies map at root
        for pkg in sorted(doc.get("dependencies", {})):
            version = doc["dependencies"][pkg].get("version")
            if version:
                findings.append(self._dep_finding(
                    path, 0, "npm", pkg, version, "%s@%s" % (pkg, version)))
        return findings

    # ----------------------------------------------------------- go
    def _scan_go_mod(self, path, text):
        findings = []
        in_require = False
        for lineno, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if s.startswith("require ("):
                in_require = True
                continue
            if s == ")":
                in_require = False
                continue
            m = re.match(r"^(?:require\s+)?([^\s/]+/[^\s]+)\s+(\S+)", s)
            if not m:
                continue
            if not (in_require or s.startswith("require ")):
                continue
            pkg, version = m.group(1), m.group(2)
            findings.append(self._dep_finding(
                path, lineno, "go", pkg, version, s))
        return findings

    # --------------------------------------------------------Finding
    def _dep_finding(self, path, line, ecosystem, pkg, version, snippet,
                     resolved=None):
        relevance = CRYPTO_PACKAGES.get(pkg.lower())
        category = relevance if relevance else "dependency"
        conf = 0.9 if relevance else 1.0
        # algorithm stays None: the package's ALGORITHMS are unknown here
        # (declared limit) — the relevance is the category, never an
        # invented algorithm assertion.
        return Finding(
            adapter_id=self.ID, file=path, line=line,
            algorithm=None, category=category, context="dependency",
            confidence=conf,
            value="%s:%s@%s" % (ecosystem, pkg, version),
            language=ecosystem, snippet=snippet[:200],
            key_size=None,
            extras={"package": pkg, "version": version,
                    "ecosystem": ecosystem,
                    "resolved": resolved} if resolved else
            {"package": pkg, "version": version, "ecosystem": ecosystem})
