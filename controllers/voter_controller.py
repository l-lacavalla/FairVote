from fastapi import FastAPI, HTTPException
from tortoise.exceptions import IntegrityError
from pathlib import Path
from dotenv import load_dotenv
import os, hmac, hashlib

from models.election_model import Election
from models.voter_election_model import VoterElection

load_dotenv()

def iter_census_lines(file_path: Path, skip_header: bool = False):
    """Legge il file una riga alla volta"""
    with file_path.open("r", encoding="utf-8") as f:
        if skip_header:
            next(f, None)
        for line in f:
            cleaned = line.strip()
            if cleaned:
                yield cleaned


def is_fiscal_code_in_censius(election_id: str, fc: str):
    """Controlla se l'elettore è nel censimento dell'elezione"""
    census_path = Path("files") / f"{election_id}.csv"
    if not census_path.exists():
        return False

    for row in iter_census_lines(census_path, skip_header=False):
        if row.upper() == fc:
            return True

    return False


async def registrate_to_elections(fiscal_code: str):
    """Registrare l'elettore ad eventuali elezioni e Restituisce un'array delle elezioni ha cui è iscritto"""
    # ricavo la lista delle elezioni aperte o in fase di registrazione
    draft_open_elections = await Election.filter(status__in=["draft", "open"]).all()

    if not draft_open_elections:
        return []

    # genero l'hash del voter con HMAC-SHA256
    secret_server = os.environ["IDENTITY_HMAC_KEY"].encode()
    fiscal_code = fiscal_code.strip().upper()
    voter_hash = hmac.new(secret_server, fiscal_code.encode(), hashlib.sha256).hexdigest()

    # contiene gli id delle elezioni in draft_open_elections
    election_ids = [election.id for election in draft_open_elections]

    # recupera eventuali record già presenti
    existing_records = await VoterElection.filter(election_id_id__in = election_ids, voter_hash = voter_hash).all()

    """Questo ragionamento è dovuto al fatto che tutte le elezioni vengono caricate nello stesso istante"""
    if len(existing_records) != 0:
        # restituisce la lista di record dove l'elettore è registrato
        return [rec.election_id_id for rec in existing_records]

    # Effettuo il controllo sul censimento delle elezioni aperte o in fase di registrazione e creo i record
    registered_election_id = []
    
    for e_id in election_ids:

        is_in_censius = is_fiscal_code_in_censius(e_id, fiscal_code)

        if is_in_censius:
            await VoterElection.create(
                election_id_id = e_id,
                voter_hash = voter_hash,
            )
            registered_election_id.append(e_id)

    return registered_election_id