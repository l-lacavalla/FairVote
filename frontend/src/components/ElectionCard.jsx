import { Link } from "react-router-dom";

export default function ElectionCard({id, type, name, description, status, voting_start, voting_end}) {
    const title = name ? `${type} - ${name}` : type;
    const start = new Date(voting_start).toLocaleString("it-IT");
    const end = new Date(voting_end).toLocaleString("it-IT");

    return (
    <div className="card mb-3 p-3">
      <h2 className="h5 mb-1">{title}</h2>
      <p className="text-muted small mb-2">
        {start} — {end}
      </p>
      <p className="mb-0">{description}</p>

      {status === "open" && (
        <Link className="btn btn-primary mt-2 align-self-start" to={`/election/${id}/vote`}>
          Vota
        </Link>
      )}

      {status === "close" && (
        <Link
          className="btn btn-outline-primary mt-2 align-self-start"
          to={`/election/${id}/results`}
        >
          Vedi risultati
        </Link>
      )}
    </div>
    )
}