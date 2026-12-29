import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getElection } from "../routes/electionRoutes.js";
import Ballot from "./Ballot.jsx";

export default function VotePage() {
  const { id } = useParams();
  const [election, setElection] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    setElection(null);
    setError(null);

    getElection(id)
      .then((data) => active && setElection(data))
      .catch(() => active && setError("Elezione non disponibile."));

    return () => { active = false; };
  }, [id]);

  let content;
  if (error) content = <div className="alert alert-danger">{error}</div>;
  else if (!election) content = <p>Caricamento scheda...</p>;
  else if (election.status !== "open") content = <p>Il seggio non è ancora aperto.</p>;
  else content = <Ballot key={election.id} election={election} onVote={(vote) => console.log(vote)} />;

  return (
    <>
      <Link to="/home">Torna alle elezioni</Link>
      <div className="mt-3">{content}</div>
    </>
  );
}