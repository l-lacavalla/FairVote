from fastapi import APIRouter, Depends
from pydantic import BaseModel

from controllers.voter_controller import registrate_to_elections, get_voter_elections
from dependences.auth_dependence import require_login

router = APIRouter()

class RegisterIn(BaseModel): # ciò che è presente nel JSON del body
    commitment: str



@router.post("/home")
async def register(body: RegisterIn, voter_hash: str = Depends(require_login)):
    ids = await registrate_to_elections(voter_hash, body.commitment)
    return {"elections_ids": [str(e.id) for e in ids]}



@router.get("/home")
async def home_elections(voter_hash: str = Depends(require_login)):
    """Restituisce l'array JSON delle elezioni non chiuse a cui l'elettore è registrato."""
    return await get_voter_elections(voter_hash)