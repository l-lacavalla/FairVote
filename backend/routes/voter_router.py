from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from uuid import UUID

from controllers.voter_controller import registrate_to_elections
from dependences.voter_dependence import is_registered
from controllers.election_controller import get_election
from dependences.auth_dependence import require_login

router = APIRouter(prefix="/voter", tags=["voter"])

class RegisterIn(BaseModel): # ciò che è presente nel JSON del body
    commitment: str



@router.post("/register")
async def register(body: RegisterIn, voter_hash: str = Depends(require_login)):
    ids = await registrate_to_elections(voter_hash, body.commitment)
    return {"elections_ids": [str(i) for i in ids]}



@router.get("/election/{e_id}")
async def election_detail(e_id: UUID, voter_hash: str = Depends(require_login)): # come dico che e_id è preso dall'url e fiscal_code dal body?
    election = await get_election(str(e_id), voter_hash)
    if election is None:
        raise HTTPException(404, "Election not available.")
    return {
        "id": str(election.id),
        "type": election.type,
        "name": election.name,
        "description": election.description,
        "status": election.status,
        "voting_start": election.voting_start,
        "voting_end": election.voting_end
    }