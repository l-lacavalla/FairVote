import { useState } from "react";
import { createElection } from "../routes/electionRoutes.js";

// Una riga per partito: "Partito: Leader, Candidato 2"
function parseParties(text) {
  return text.split("\n").filter((line) => line.trim()).map((line) => {
    const [party, list = ""] = line.split(":");
    return {
      party: party.trim(),
      candidates: list.split(",").map((n) => n.trim()).filter(Boolean)
        .map((name, i) => ({ name, role: i === 0 ? "leader" : "candidate" })),
    };
  });
}

export default function CreateElection() {
  const [type, setType] = useState("national");
  const [message, setMessage] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);

    try {
      await createElection({
        type,
        name: data.get("name"),
        description: data.get("description"),
        voting_start: data.get("voting_start"),
        voting_end: data.get("voting_end"),
        candidates: type === "referendum" ? ["Si", "No"] : parseParties(data.get("candidates")),
        census_file: data.get("census_file"),
      });
      setMessage("Elezione inviata.");
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1 className="h3 mb-4">Crea un'elezione</h1>

      <select className="form-select mb-3" aria-label="Tipo" value={type}
              onChange={(e) => setType(e.target.value)}>
        <option value="national">Nazionale</option>
        <option value="regional">Regionale</option>
        <option value="municipal">Comunale</option>
        <option value="referendum">Referendum</option>
      </select>

      {type !== "national" && type !== "referendum" && (
        <input name="name" className="form-control mb-3" placeholder="Nome" aria-label="Nome"/>
      )}

      <textarea name="description" className="form-control mb-3"
                placeholder="Descrizione" aria-label="Descrizione" />

      <label className="form-label" htmlFor="voting_start">Apertura</label>
      <input id="voting_start" name="voting_start" type="datetime-local" className="form-control mb-3" />

      <label className="form-label" htmlFor="voting_end">Chiusura</label>
      <input id="voting_end" name="voting_end" type="datetime-local" className="form-control mb-3" />

      {type !== "referendum" && (
        <textarea name="candidates" className="form-control mb-3" rows={6} aria-label="Candidati"
                  placeholder={"Lista A: Mario Rossi, Anna Bianchi\nLista B: Luca Verdi"} />
      )}

      <label className="form-label" htmlFor="census_file">Censimento (.csv)</label>
      <input id="census_file" name="census_file" type="file" className="form-control mb-3" />

      <button type="submit" className="btn btn-primary">Crea elezione</button>
      {message && <p className="mt-3" role="status">{message}</p>}
    </form>
  );
}