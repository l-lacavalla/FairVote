from fastapi import FastAPI, HTTPException
from tortoise.transactions import in_transaction
from pathlib import Path
from dotenv import load_dotenv
import os, hmac, hashlib

from models.election_model import Election
from models.voter_election_model import VoterElection
from models.merkle_tree_model import MerkleTree
from controllers.merkle_tree_controller import create_node

load_dotenv()

def iter_census_lines(file_path: Path):
    """Legge il file una riga alla volta"""
    with file_path.open("r", encoding="utf-8") as f:
        for line in f:
            cleaned = line.strip()
            if cleaned:
                yield cleaned


def is_voter_in_censius(election_id: str, hash: str):
    """Controlla se l'elettore è nel censimento dell'elezione"""
    census_path = Path("files") / f"{election_id}.csv"
    if not census_path.exists():
        return False

    for row in iter_census_lines(census_path):
        if row == hash:
            return True

    return False


def compute_voter_hash(fiscal_code: str):
    """Generazione dell'hash del voter con HMAC-SHA256"""
    secret_server = os.environ["IDENTITY_HMAC_KEY"].encode()
    fiscal_code = fiscal_code.strip().upper().removeprefix("TINIT-")
    
    return hmac.new(secret_server, fiscal_code.encode(), hashlib.sha256).hexdigest()



async def registrate_to_elections(hash: str, commitment: str):
    """Registrare l'elettore ad eventuali elezioni e Restituisce un'array delle elezioni ha cui è iscritto"""
    # ricavo la lista delle elezioni aperte o in fase di registrazione
    draft_open_elections = await Election.filter(status__in=["draft", "open"]).all()

    if not draft_open_elections:
        return []

    # recupera eventuali record già presenti
    existing_records = await VoterElection.filter(election_id_id__in = [e.id for e in draft_open_elections], voter_hash = hash).all()

    registered_ids = {rec.election_id_id for rec in existing_records}

    # Effettuo il controllo sul censimento delle elezioni aperte o in fase di registrazione e creo i record
    registered_election: list[Election] = []
    
    for election in draft_open_elections:
        if election.id in registered_ids:
            continue
    
        is_in_censius = is_voter_in_censius(str(election.id), hash)
    
        if is_in_censius:
            async with in_transaction():
                rec = await VoterElection.create(
                    election_id_id = election.id,
                    voter_hash = hash,
                )
    
                await create_node(election.tree_id_id, commitment)
    
                rec.is_registered = True
                await rec.save(update_fields=["is_registered"])

                status_val = (
                election.status.value
                if hasattr(election.status, "value")
                else election.status
                )
                
                if status_val == "open":
                    tree = await MerkleTree.get(id=election.tree_id_id)
                    election.published_leaves = tree.leaves_count
                    election.published_root = tree.merkle_root
                    await election.save(update_fields=["published_leaves", "published_root"])
    
            registered_election.append(election)

    return registered_election



def _serialize_election(e: Election) -> dict:
    return {
        "id": str(e.id),
        "type": e.type.value if hasattr(e.type, "value") else e.type,
        "name": e.name,
        "description": e.description,
        "status": e.status.value if hasattr(e.status, "value") else e.status,
        "voting_start": e.voting_start.isoformat(),
        "voting_end": e.voting_end.isoformat(),
        "candidates": e.candidates,
    }


async def get_voter_elections(hash: str) -> list[dict]:
    """Restituisce le elezioni attive/aperte dell'elettore e le elezioni chiuse."""
    records = await VoterElection.filter(
        voter_hash=hash,
        is_registered=True,
    ).select_related("election_id").all()

    result = []
    seen_ids: set[str] = set()

    for rec in records:
        e = rec.election_id
        if e.status != "close":
            eid = str(e.id)
            if eid not in seen_ids:
                seen_ids.add(eid)
                result.append(_serialize_election(e))

    closed_elections = await Election.filter(status="close").all()
    for e in closed_elections:
        eid = str(e.id)
        if eid not in seen_ids:
            seen_ids.add(eid)
            result.append(_serialize_election(e))

    return result