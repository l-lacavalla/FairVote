from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv
import os, hmac, hashlib

from models.election_model import Election
from models.voter_election_model import VoterElection


async def is_registered(election_id: str, hash: str):
    if not election_id:
        raise HTTPException(409, 'Election id missed.')

    if not hash:
        raise HTTPException(409, 'Hash code missed.')

    election = await Election.get_or_none(id = election_id)
    
    if election is None:
        raise HTTPException(404, "Election not exists.")

    rec = await VoterElection.get_or_none(election_id=election_id, voter_hash=hash)

    if rec is None:
        return False

    return bool(rec.is_registered)