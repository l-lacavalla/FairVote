from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from pydantic import BaseModel
from uuid import UUID

from controllers.election_controller import create_election
from controllers.election_controller import get_election
from dependences.auth_dependence import require_login

router = APIRouter(prefix="/election", tags=["election"])

@router.post("/create")
async def create(
    type: str = Form(),
    description: str = Form(),
    voting_start: str = Form(),
    voting_end: str = Form(),
    census_file: UploadFile = File(),
    name: str | None = Form(None),
    candidates: str | None = Form(None),
):
    await create_election(type, description, voting_start, voting_end, census_file, name, candidates)


@router.get("/{e_id}")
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
        "voting_start": election.voting_start.isoformat(),
        "voting_end": election.voting_end.isoformat(),
        "candidates": election.candidates
    }