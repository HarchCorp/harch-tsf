"""tsf.adapters — the discovery adapters of chantier 77 (Discovery
Infrastructure).

Four real adapters, each a declared source with explicit scope and limits
(BRIEF-77 §2):

  source_code  — contextual source-code analysis (NOT grep: comment /
                 string / code classification, import tracking, key-size
                 extraction, per-context confidence)
  tls_config   — declared TLS configuration (nginx / Apache directives)
  ssh_config   — declared SSH configuration (sshd_config / ssh_config)
  lockfiles    — dependency manifests (requirements.txt, package-lock.json,
                 go.mod)

Common rules (tsf.adapters.base.AdapterBase):
  * The adapter DECLARES what it sees and what it does not see; a
    declaration without at least one limit is invalid (contract rule —
    the founding honesty rule of the chantier, executable).
  * run(files) reads real bytes only; findings reference real
    (file, line, snippet) triples. Nothing is invented.
  * Outputs are deterministic: same inputs -> same findings (sorted).
"""
from tsf.adapters.base import AdapterBase, Finding  # noqa: F401
from tsf.adapters.source_code import SourceCodeAdapter  # noqa: F401
from tsf.adapters.tls_config import TLSConfigAdapter  # noqa: F401
from tsf.adapters.ssh_config import SSHConfigAdapter  # noqa: F401
from tsf.adapters.lockfiles import LockfileAdapter  # noqa: F401

ADAPTERS = [SourceCodeAdapter, TLSConfigAdapter, SSHConfigAdapter,
            LockfileAdapter]

__all__ = ["AdapterBase", "Finding", "SourceCodeAdapter",
           "TLSConfigAdapter", "SSHConfigAdapter", "LockfileAdapter",
           "ADAPTERS"]
