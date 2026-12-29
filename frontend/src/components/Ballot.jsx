import { useState } from "react";

const MAX_CHOICES = 3;

export default function Ballot({ election, onVote }) {
  const [party, setParty] = useState(null);
  const [choices, setChoices] = useState([]);

  const isReferendum = election.type === "referendum";

  function toggle(partyName, name) {
    if (party && party !== partyName) return; // stesso partito
    const selected = choices.includes(name);
    if (!selected && choices.length >= MAX_CHOICES) return; // massimo 3

    const next = selected ? choices.filter((c) => c !== name) : [...choices, name];
    setChoices(next);
    setParty(next.length ? partyName : null);
  }

  function reset() {
    setChoices([]);
    setParty(null);
  }

  function handleSubmit(e) {
    e.preventDefault();
    onVote({ electionId: election.id, party: isReferendum ? null : party, choices });
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2 className="h4">{election.description}</h2>

      {isReferendum ? (
        <div className="my-3">
          {election.candidates.map((option) => (
            <label key={option} className="form-check form-check-inline fs-4">
              <input type="radio" name="referendum" className="form-check-input"
                     checked={choices[0] === option}
                     onChange={() => setChoices([option])} />
              <span className="form-check-label">{option}</span>
            </label>
          ))}
        </div>
      ) : (
        <>
          <p>Scegli al massimo {MAX_CHOICES} candidati dello stesso partito.</p>
          <div className="row g-3 mb-3">
            {election.candidates.map((list) => (
              <div key={list.party} className="col-12 col-md">
                <fieldset className="border rounded p-3 h-100"
                          disabled={party !== null && party !== list.party}>
                  <legend className="fs-5">{list.party}</legend>
                  {list.candidates.map((c) => (
                    <label key={c.name} className="form-check">
                      <input type="checkbox" className="form-check-input"
                             checked={party === list.party && choices.includes(c.name)}
                             disabled={choices.length >= MAX_CHOICES && !choices.includes(c.name)}
                             onChange={() => toggle(list.party, c.name)} />
                      <span className="form-check-label">
                        {c.name}{c.role === "leader" && <strong> (leader)</strong>}
                      </span>
                    </label>
                  ))}
                </fieldset>
              </div>
            ))}
          </div>
        </>
      )}

      <button type="submit" className="btn btn-primary me-2" disabled={choices.length === 0}>
        Conferma voto
      </button>
      <button type="button" className="btn btn-outline-secondary" onClick={reset}>
        Annulla scelte
      </button>
    </form>
  );
}