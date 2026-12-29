import { poseidon2 } from "poseidon-lite";

function randomField() {
  const bytes = crypto.getRandomValues(new Uint8Array(31));
  return BigInt("0x" + Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join(""));
}

/**
 * Recupera (o genera una sola volta) secret e nullifier nella memoria locale del dispositivo.
 */
export function getVoterSecrets() {
  let secrets = JSON.parse(localStorage.getItem("voterSecrets"));

  if (!secrets) {
    secrets = {
      nullifier: randomField().toString(),
      secret: randomField().toString(),
    };
    localStorage.setItem("voterSecrets", JSON.stringify(secrets));
  }

  return secrets;
}

// commitment = Poseidon(Secret, Nullifier)
export function getCommitment() {
  const secrets = getVoterSecrets();
  const hash = poseidon2([BigInt(secrets.secret), BigInt(secrets.nullifier)])
  return "0x" + hash.toString(16).padStart(64, "0");
}

/**
 * Restituisce il commitment in formato esadecimale 0x... (66 caratteri), sicuro per JSON/API.
 */
export function getCommitmentString() {
  return "0x" + getCommitment().toString(16).padStart(64, "0");
}
