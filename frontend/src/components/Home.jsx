import { useState, useEffect, useRef } from "react";
import ElectionCard from "./ElectionCard.jsx";
import { getElections, registerToElections } from "../routes/voterRoutes.js";

export default function Home() {
  const [elections, setElections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const started = useRef(false);

  // TODO: temporaneo, sostituire con getCommitment()
  const TEMP_COMMITMENT = "0x" + "3039".padStart(64, "0")

  useEffect(() => {
    if (started.current) return; // evita il doppio POST di StrictMode
    started.current = true;

    const loadElections = async () => {
      // Se la registrazione fallisce, mostro comunque le elezioni già registrate
      try {
        await registerToElections(TEMP_COMMITMENT);
      } catch (err) {
        console.error("Errore nella registrazione:", err);
      }

      try {
        const data = await getElections();
        setElections(Array.isArray(data) ? data : []);
      } catch (err) {
        console.error("Errore nel recupero delle elezioni:", err);
        setError("Impossibile caricare le elezioni.");
      } finally {
        setLoading(false);
      }
    };

    loadElections();
  }, []);

  if (loading) return <p>Caricamento elezioni...</p>;
  if (error) return <div className="alert alert-danger">{error}</div>;

  return (
    <>
      <h1>Elezioni</h1>
      {elections.length === 0 ? (
        <p>Nessuna elezione disponibile al momento.</p>
      ) : (
        elections.map((election) => (
          <ElectionCard
            key={election.id}
            id={election.id}
            type={election.type}
            name={election.name}
            description={election.description}
            status={election.status}
            voting_start={election.voting_start}
            voting_end={election.voting_end}
          />
        ))
      )}
    </>
  );
}
