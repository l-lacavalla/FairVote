from fastapi import FastAPI, UploadFile, HTTPException # Per catturare gli errori
from tortoise.exceptions import IntegrityError
from tortoise.transactions import in_transaction
from datetime import datetime, timezone
from pathlib import Path
import json, hashlib

from models.election_model import Election
from models.merkle_tree_model import MerkleTree, MerkleNode
from models.voter_election_model import VoterElection

from controllers.merkle_tree_controller import create_tree
from controllers.blockchain_controller import sync_election_to_chain
from dependences.voter_dependence import is_registered
from controllers.voter_controller import compute_voter_hash

PAGE = 10_000

def hash_census(census_file: UploadFile, skip_header: bool = False):
    """Legge il file e restituisce i codici fiscali hashati"""
    census_file.file.seek(0)
    hashes = []

    for idx, raw_line in enumerate(census_file.file):
        if skip_header and idx == 0:
            continue

        line = raw_line.decode("utf-8-sig").strip()
        if not line:
            continue

        hashes.append(compute_voter_hash(line))

    return hashes

def save_census(hashes: list, election_id: str):
    """Salva il file in un path del server"""
    destination = Path("files") / f"{election_id}.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(hashes) + ("\n" if hashes else ""), encoding="utf-8")

def sha256_file(path: Path):
    h = hashlib.sha256()

    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)

    return h.hexdigest()

def _parse_candidates(candidates: list | str | None) -> list:
    if candidates is None:
        return []
    if isinstance(candidates, str):
        parsed = json.loads(candidates)
        if not isinstance(parsed, list):
            raise HTTPException(400, "candidates must be a JSON list.")
        return parsed
    if isinstance(candidates, list):
        return candidates
    raise HTTPException(400, "Invalid candidates format.")



async def on_election_open(election: Election):
    """Inizializzo i valori di published_leaves e published_root"""
    tree = await MerkleTree.get(id=election.tree_id_id)

    election.published_leaves = tree.leaves_count
    election.published_root = tree.merkle_root

    await election.save(update_fields=["published_leaves", "published_root"])
    await sync_election_to_chain(election)

async def exported_leaves(election: Election):
    path = Path("archive") / f"{election.id}_leaves.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    
    written = 0
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        offset = 0
        while True:
            rows = await MerkleNode.filter(tree_id = election.tree_id_id, level=0).order_by("node_index").offset(offset).limit(PAGE).values_list("value", flat=True)
    
            if not rows:
                break
    
            for value in rows:
                f.write(value + "\n")
    
            written += len(rows)
            offset += PAGE
    
    tree = await MerkleTree.get(id=election.tree_id_id)
    if written != tree.leaves_count:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"Exported leaves {written} != leaves_count {tree.leaves_count}")
    
    tmp.replace(path)
    return path

async def on_election_close(election: Election):
    """Genero l'hash dei nodi del Merkle Tree, i quali vengono cancellati assieme al censimento"""
    if not election.archive_hash:
        path = await exported_leaves(election)
        election.archive_hash = sha256_file(path)
        await election.save(update_fields=["archive_hash"])

    async with in_transaction():
        await MerkleNode.filter(tree_id=election.tree_id_id, level__gt=0).delete()
        await VoterElection.filter(election_id=election.id).delete()

    Path("files", f"{election.id}.csv").unlink(missing_ok=True)
    await sync_election_to_chain(election)



async def create_election(
        type: str,
        description: str,
        voting_start: str,
        voting_end: str,
        census_file: UploadFile,
        name: str | None = None,
        candidates: list | str | None = None,
    ):
    """Creazione election e upload del Censimento da parte di un funzionario pubblico"""
    if not (type and description and voting_start and voting_end):
        raise HTTPException(status_code=400, detail="Missing required election fields.")

    if type not in ("national", "referendum") and not name:
        raise HTTPException(status_code=400, detail="Name is required for regional/municipal elections.")

    if type not in ("referendum") and not candidates:
        raise HTTPException(status_code=400, detail="Candidate is required for national/regional/municipal elections.")

    parsed_candidates = _parse_candidates(candidates)
    
    # Controlla che il file .csv sia stato caricato e che sia con l'estensione corretta
    if not census_file.filename or not census_file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code = 400, detail="Census file not uploaded or it doesn't end with '.csv'.")

    hashes = hash_census(census_file)
    if not hashes:
        raise HTTPException(422, "Census file is empy.")

    n_eligible_voters = len(hashes)
    
    try:
        tree = await create_tree(n_eligible_voters)
        if (type=="national" or type=="referendum"):
            election = await Election.create(
                type = type,
                description = description,
                voting_start = voting_start,
                voting_end = voting_end,
                candidates = parsed_candidates,
                eligible_count = n_eligible_voters,
                tree_id = tree,
            )
        else:
            election = await Election.create(
                type = type,
                name = name,
                description = description,
                voting_start = voting_start, # TIMESTAMP: '2026-12-21 15:30:54+02'
                voting_end = voting_end,
                candidates = parsed_candidates,
                eligible_count = n_eligible_voters,
                tree_id = tree,
            )

        save_census(hashes, str(election.id))        
        return election
    
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Missing value in input data.")



async def update_election_status():
    """Aggiorna lo status dell'election in automatico quando la data corrente corrisponde a voting_start o a voting_end"""
    now = datetime.now(timezone.utc)

    # voting_start__lte ho aggiunto _lte per dire minore o uguale
    # Per ogni elezione che passa da status 'draft' -> 'open' devo instanziare published_root e published_leaves
    to_open = await Election.filter(status="draft", voting_start__lte = now)
    for election in to_open:
        if await Election.filter(id=election.id, status="draft").update(status="open"):
            await on_election_open(election)


    # Per ogni elezione che passa da status 'open' -> 'close' devo instanziare archive_hash e poi eliminare censimento e nodi del tree
    to_close = await Election.filter(status="open", voting_end__lte = now)
    for election in to_close:
        if await Election.filter(id=election.id, status="open").update(status="close"):
            await on_election_close(election)



async def get_election(id: str, hash: str):
    if id == "":
        raise HTTPException(409, "Election id missed.")

    election = await Election.get_or_none(id=id)
    if election is None:
        raise HTTPException(404, "Election not found.")

    # Le elezioni chiuse sono consultabili per i risultati (VoterElection è stato cancellato per privacy)
    if election.status == "close":
        return election

    voter_status = await is_registered(id, hash)
    if not voter_status:
        return None

    return election