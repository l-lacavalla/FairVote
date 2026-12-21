from fastapi import HTTPException # Per catturare gli errori
from tortoise.exceptions import IntegrityError
from datetime import datetime, timezone
from dotenv import load_dotenv
import os, hmac, hashlib

from models.election_model import Election, ElectionType
from models.voter_election_model import VoterElection
from models.merkle_tree_model import MerkleTree
from controllers.merkle_tree_controller import create_tree

load_dotenv()

async def create_election(
        type: str,
        description: str,
        voting_start: str,
        voting_end: str,
        name: str = ""
    ):
    """Creazione election da parte di un funzionario pubblico"""
    try:
        if (type!="" and description!="" and voting_start!="" and voting_end!=""):
            tree = await create_tree()
            if (type=="national" or type=="referendum"):
                return await Election.create(
                    type = type,
                    description = description,
                    voting_start = voting_start,
                    voting_end = voting_end,
                    tree_id = tree,
                )
            else:
                if (name!=""):
                    return await Election.create(
                        type = type,
                        name = name,
                        description = description,
                        voting_start = voting_start, # TIMESTAMP: '2026-12-21 15:30:54+02'
                        voting_end = voting_end,
                        tree_id = tree,
                    )
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Missing value in input data.")

async def update_election_status():
    """Aggiorna lo status dell'election in automatico quando la data corrente corrisponde a voting_start o a voting_end"""
    current_date = datetime.now(timezone.utc)

    # voting_start__lte e voting_end__lte ho aggiunto __lte per dire minore o uguale
    await Election.filter(
        status="draft",
        voting_start__lte = current_date
    ).update(status="open")

    await Election.filter(
        status="open",
        voting_end__lte = current_date
    ).update(status="close")




"""
# generazione dell'id del voter
    secret_server = os.environ["IDENTITY_HMAC_KEY"].encode()
    cf = fiscal_code.strip().upper()
    hash = hmac.new(secret_server, cf.encode(), hashlib.sha256).hexdigest()

    # controllo che l'elettore non si sia già registrato
    has_id = await Voter.exists(id=hash)

    if has_id == False:
        voter = await Voter.create(
            id = hash
        )
        return {"ok": True, "message": "Voter successfully registered."}
    else:
        return {"ok": True, "message": "Voter successfully logged."}
"""