import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getElection, getElectionResults } from "../routes/electionRoutes.js";
import { decodeVoteCode } from "../zk/voteClient.js";

export default function ResultsPage() {
  const { id } = useParams();
  const [election, setElection] = useState(null);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;

    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [electionData, resultsData] = await Promise.all([
          getElection(id),
          getElectionResults(id),
        ]);
        if (!active) return;
        setElection(electionData);
        setResults(Array.isArray(resultsData?.results) ? resultsData.results : []);
      } catch (err) {
        if (!active) return;
        setError(err.message || "Impossibile caricare i risultati.");
      } finally {
        if (active) setLoading(false);
      }
    }

    if (id) load();
    return () => {
      active = false;
    };
  }, [id]);

  const totalVotes = useMemo(
    () => results.reduce((acc, item) => acc + Number(item.count || 0), 0),
    [results]
  );

  const decodedRows = useMemo(() => {
    return results
      .map((item) => {
        const voteCode = Number(item.voteCode);
        const count = Number(item.count || 0);
        const label = election
          ? decodeVoteCode(election, voteCode)
          : `Codice #${voteCode}`;
        const pct = totalVotes > 0 ? ((count / totalVotes) * 100).toFixed(1) : "0.0";
        return { voteCode, count, label, pct };
      })
      .sort((a, b) => b.count - a.count);
  }, [results, election, totalVotes]);

  return (
    <>
      <Link to="/home">Torna alle elezioni</Link>

      <div className="mt-3">
        <h1 className="h3">
          {election?.name ? `${election.type} - ${election.name}` : election?.type || "Risultati"}
        </h1>
        {election?.description && <p className="text-muted">{election.description}</p>}

        {loading && <p>Caricamento risultati on-chain...</p>}
        {error && <div className="alert alert-warning">{error}</div>}

        {!loading && !error && (
          <>
            <p className="fw-semibold">Totale voti scrutinati: {totalVotes}</p>

            {decodedRows.length === 0 ? (
              <p>Nessun voto registrato per questa elezione.</p>
            ) : (
              <table className="table table-striped align-middle">
                <thead>
                  <tr>
                    <th>Opzione / Preferenza</th>
                    <th>Codice</th>
                    <th className="text-end">Voti</th>
                    <th className="text-end">%</th>
                  </tr>
                </thead>
                <tbody>
                  {decodedRows.map((row) => (
                    <tr key={row.voteCode}>
                      <td>{row.label}</td>
                      <td><code>{row.voteCode}</code></td>
                      <td className="text-end">{row.count}</td>
                      <td className="text-end">{row.pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </>
        )}
      </div>
    </>
  );
}