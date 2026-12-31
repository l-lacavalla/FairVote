import * as snarkjs from "snarkjs";
import { getVoterSecrets } from "../commitment.js";

const WASM_URL = "/zk/vote.wasm";
const ZKEY_URL = "/zk/vote_final.zkey";

export function uuidToUint256String(uuid) {
  return BigInt("0x" + uuid.replace(/-/g, "")).toString();
}

/**
 * Codifica la scelta di Ballot.jsx in un intero positivo `voteCode` (> 0)
 * compatibile con il circuito ZK e con FairVote.sol.
 */
export function encodeVoteCode(election, vote) {
  if (election.type === "referendum") {
    const idx = election.candidates.indexOf(vote.choices[0]);
    if (idx < 0) throw new Error("Opzione referendum non valida");
    return idx + 1;
  }

  const partyIdx = election.candidates.findIndex((l) => l.party === vote.party);
  if (partyIdx < 0) throw new Error("Partito non valido");

  const list = election.candidates[partyIdx].candidates;
  const candidateIndices = vote.choices
    .map((name) => {
      const idx = list.findIndex((c) => c.name === name);
      if (idx < 0) throw new Error(`Candidato non valido: ${name}`);
      return idx + 1;
    })
    .sort((a, b) => a - b);

  const [c1 = 0, c2 = 0, c3 = 0] = candidateIndices;
  return (partyIdx + 1) * 1_000_000 + c1 * 10_000 + c2 * 100 + c3;
}

export function decodeVoteCode(election, voteCode) {
  const code = Number(voteCode);
  if (election.type === "referendum") {
    return election.candidates[code - 1] || `Opzione #${code}`;
  }

  const partyIdx = Math.floor(code / 1_000_000) - 1;
  const rem1 = code % 1_000_000;
  const c1 = Math.floor(rem1 / 10_000);
  const rem2 = rem1 % 10_000;
  const c2 = Math.floor(rem2 / 100);
  const c3 = rem2 % 100;

  const partyObj = election.candidates[partyIdx];
  
  if (!partyObj) return `Codice #${code}`;

  const chosenNames = [c1, c2, c3]
    .filter((i) => i > 0)
    .map((i) => partyObj.candidates[i - 1]?.name || `#${i}`);

  return `${partyObj.party}: ${chosenNames.join(", ")}`;
}

/**
 * Genera la prova Groth16 interamente nel browser usando vote.wasm e vote_final.zkey.
 * I segreti (`secret`, `nullifier`) non lasciano mai il dispositivo.
 */
export async function generateZkVoteProof({ election, vote, merkleProof }) {
  const { secret, nullifier } = getVoterSecrets();
  const voteCode = encodeVoteCode(election, vote);

  const input = {
    secret: secret.toString(),
    nullifier: nullifier.toString(),
    pathElements: merkleProof.pathElements,
    pathIndices: merkleProof.pathIndices,
    root: merkleProof.root.toString(),
    electionId: uuidToUint256String(election.id),
    candidateId: voteCode.toString(),
  };

  const { proof, publicSignals } = await snarkjs.groth16.fullProve(
    input,
    WASM_URL,
    ZKEY_URL
  );

  const calldata = await snarkjs.groth16.exportSolidityCallData(proof, publicSignals);
  const [pA, pB, pC, pubSignals] = JSON.parse(`[${calldata}]`);

  return {
    pA,
    pB,
    pC,
    nullifierHash: BigInt(pubSignals[0]).toString(),
    voteCode,
  };
}
