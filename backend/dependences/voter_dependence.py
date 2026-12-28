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

    if not await Election.get(id = election_id):
        raise HTTPException(404, "Election not exists.")

    rec = await VoterElection.get_or_none(election_id=election_id, voter_hash=hash)

    if rec.is_registered == True:
        return True
    else:
        return False