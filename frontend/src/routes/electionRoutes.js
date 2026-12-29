import { API_URL } from "./authRoutes.js";

export async function createElection({
  type,
  name,
  description,
  voting_start,
  voting_end,
  candidates = [],
  census_file, // oggetto File preso da <input type="file">
}) {
  const formData = new FormData();
  formData.append("type", type);
  if (name) formData.append("name", name);
  formData.append("description", description);
  formData.append("voting_start", new Date(voting_start).toISOString());
  formData.append("voting_end", new Date(voting_end).toISOString());
  formData.append("candidates", JSON.stringify(candidates));
  formData.append("census_file", census_file);

  // Niente Content-Type: lo imposta il browser, con il boundary corretto
  const res = await fetch(`${API_URL}/election/create`, {
    method: "POST",
    credentials: "include",
    body: formData,
  });
  if (!res.ok) throw new Error("Error in createElection");
  return res.json();
}

export async function getElection(id) {
  const res = await fetch(`${API_URL}/election/${encodeURIComponent(id)}`, {
    method: "GET",
    credentials: "include",
  });
  if (!res.ok) throw new Error("Error in getElection");
  return res.json();
}

export async function getMerkleProof(electionId, commitment) {
  const params = new URLSearchParams({ commitment });
  const res = await fetch(
    `${API_URL}/election/${encodeURIComponent(electionId)}/merkle-proof?${params.toString()}`,
    {
      method: "GET",
      credentials: "include",
    }
  );
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Impossibile ottenere la Merkle proof");
  }
  return res.json();
}

/**
 * Proxy Pattern: invia al backend esclusivamente il pacchetto anonimo
 * (prova ZK, nullifierHash, voteCode), senza cookie di sessione.
 */
export async function submitVote(electionId, payload) {
  const res = await fetch(`${API_URL}/election/${encodeURIComponent(electionId)}/vote`, {
    method: "POST",
    credentials: "omit",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || "Errore durante l'invio del voto");
  }
  return data;
}

export async function getElectionResults(electionId) {
  const res = await fetch(`${API_URL}/election/${encodeURIComponent(electionId)}/results`, {
    method: "GET",
    credentials: "include",
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Risultati non disponibili");
  }
  return res.json();
}

/**
 * Observer Pattern: sottoscrive il client agli eventi VoteCasted emessi dallo Smart Contract.
 */
export function subscribeToVoteEvents(electionId, onVoteCasted, onError) {
  const source = new EventSource(
    `${API_URL}/election/${encodeURIComponent(electionId)}/events`
  );

  source.addEventListener("VoteCasted", (msg) => {
    try {
      const data = JSON.parse(msg.data);
      onVoteCasted?.(data);
    } catch (err) {
      console.error("Errore parsing evento VoteCasted:", err);
    }
  });

  if (onError) {
    source.onerror = onError;
  }

  return () => source.close();
}
