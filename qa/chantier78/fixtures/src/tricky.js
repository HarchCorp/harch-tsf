// Tricky cases — FP/FN control fixture (chantier 78, founder axis #2).
// Comments mentioning SHA-256, X25519 or ML-KEM are mentions, never findings.
const crypto = require('crypto');
const path = require('path');              // non-crypto module — no finding

/* Legacy block comment (opened here:
 * mentions SHA256 and MD5 across multiple lines — never findings
 */
const JWT_ALG = "RS256";                    // string literal — declared jwt alg

function later() {
  // TODO: migrate to X25519 handshake (mention only)
  return null;
}

function afterBlockClose(key, data) {
  /* inline block */ const mac = crypto.createHmac('sha256', key);
  return mac;
}

function escapedString() {
  return "we'll keep \"sha256\" as the fallback digest";
}

function bareProperty(obj) {
  obj.sha256 = 1;                           // bare property — NOT a finding
  return obj;
}

function signData(data, key) {
  return crypto.sign('sha256', data, key);  // real signature API — found
}
