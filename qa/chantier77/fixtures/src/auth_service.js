// Legacy auth service — token issuance and key rotation.
// Reference application module (fixtures, chantier 77).

const crypto = require('crypto');

const JWT_ALG = 'RS256';
const TOKEN_TTL = 3600;

function issueToken(payload, secret) {
  const hmac = crypto.createHmac('sha256', secret);
  return hmac.update(JSON.stringify(payload)).digest('hex');
}

function makeSigningKey() {
  const { privateKey } = crypto.generateKeyPairSync('rsa', {
    modulusLength: 2048,
    publicKeyEncoding: { type: 'spki', format: 'pem' },
    privateKeyEncoding: { type: 'pkcs8', format: 'pem' },
  });
  return privateKey;
}

function sealPayload(key, iv, payload) {
  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  return Buffer.concat([cipher.update(payload), cipher.final()]);
}

module.exports = { issueToken, makeSigningKey, sealPayload, JWT_ALG };
