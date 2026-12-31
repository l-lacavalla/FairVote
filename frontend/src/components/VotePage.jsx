import { useEffect, useRef, useState } from "react";
import { useParams, Link } from "react-router-dom";

import {
  getElection,
  getMerkleProof,
  submitVote,
  subscribeToVoteEvents,
} from "../routes/electionRoutes.js";
import { getCommitmentString } from "../commitment.js";
import { generateZkVoteProof } from "../zk/voteClient.js";
import Ballot from "./Ballot.jsx";

export default function VotePage() {
  const { id } = useParams();
  const [election, setElection] = useState(null);
  const [error, setError] = useState(null);
  const [voteStage, setVoteStage] = useState("idle"); // idle | generating | pending | confirmed
  const [voteError, setVoteError] = useState(null);
  const [txReceipt, setTxReceipt] = useState(null);
  const trackedNullifierRef = useRef(null); // memorizza il nullifierHash dell'ultimo voto inviato per confrontarlo con gli eventi VoteCasted on-chain

  useEffect(() => {
    let active = true;

    getElection(id)
      .then((data) => {
        if (!active) return;
        setError(null);
        setElection(data);
      })
      .catch(() => {
        if (!active) return;
        setElection(null);
        setError("Elezione non disponibile.");
      });

    return () => {
      active = false;
    };
  }, [id]);

  // Observer Pattern: aggiorna la UI in modo reattivo alla conferma on-chain di VoteCasted
  useEffect(() => {
    if (!id) return undefined; //se id è vuoto, non sottoscrivere eventi

    //altrimenti, sottoscrive il client agli eventi VoteCasted emessi dallo Smart Contract
    const unsubscribe = subscribeToVoteEvents(id, (event) => {
      if (
        
        trackedNullifierRef.current &&
        String(event.nullifier_hash) === String(trackedNullifierRef.current)
      ) {
        setTxReceipt(event);
        setVoteStage("confirmed");
      }
    });

    return unsubscribe;
  }, [id]); //quando cambia l'id dell'elezione, si annulla la sottoscrizione precedente e se ne crea una nuova

  async function handleVote(vote) {
    setVoteError(null);
    setVoteStage("generating");

    try {
      const commitment = getCommitmentString();
      const merkleProof = await getMerkleProof(id, commitment);
      const proofPayload = await generateZkVoteProof({
        election,
        vote,
        merkleProof,
      });

      trackedNullifierRef.current = proofPayload.nullifierHash;
      setVoteStage("pending");

      const confirmation = await submitVote(id, proofPayload);
      setTxReceipt((prev) => prev || confirmation);
      setVoteStage("confirmed");
    } catch (err) {
      console.error("Errore durante il voto ZK:", err);
      setVoteError(err.message || "Errore durante l'invio del voto.");
      setVoteStage("idle");
    }
  }

  let content;
  if (error) {
    content = <div className="alert alert-danger">{error}</div>;
  } else if (!election) {
    content = <p>Caricamento scheda...</p>;
  } else if (election.status !== "open") {
    content = <p>Il seggio non è ancora aperto.</p>;
  } else if (voteStage === "confirmed") {
    content = (
      <div className="alert alert-success">
        <h2 className="h5">Voto registrato sulla blockchain!</h2>
        <p className="mb-1">
          La tua prova ZK-SNARK è stata verificata on-chain e l&apos;evento{" "}
          <code>VoteCasted</code> è stato confermato.
        </p>
        {txReceipt?.tx_hash && (
          <p className="mb-0 small text-muted">
            Transazione: <code>{txReceipt.tx_hash}</code> (Blocco #{txReceipt.block_number})
          </p>
        )}
      </div>
    );
  } else {
    content = (
      <>
        {voteError && <div className="alert alert-danger">{voteError}</div>}
        {voteStage === "generating" && (
          <div className="alert alert-info">
            Generazione della prova ZK-SNARK locale in corso (i tuoi segreti non lasciano il dispositivo)...
          </div>
        )}
        {voteStage === "pending" && (
          <div className="alert alert-warning">
            Prova inviata al Proxy: in attesa di conferma dal nodo blockchain...
          </div>
        )}
        <Ballot key={election.id} election={election} onVote={handleVote} />
      </>
    );
  }

  return (
    <>
      <Link to="/home">Torna alle elezioni</Link>
      <div className="mt-3">{content}</div>
    </>
  );
}
