from fastapi import APIRouter, UploadFile, File, Form
from pydantic import BaseModel
from uuid import UUID

from controllers.election_controller import create_election

router = APIRouter(prefix="/election", tags=["election"])

class RegisterIn(BaseModel): # ciò che è presente nel JSON del body
    type: str
    description: str
    voting_start: str
    voting_end: str
    census_file: UploadFile
    name: str | None

@router.post("/create")
async def create(
    type: str = Form(),
    description: str = Form(),
    voting_start: str = Form(),
    voting_end: str = Form(),
    census_file: UploadFile = File(),
    name: str | None = Form(None),
):
    await create_election(type, description, voting_start, voting_end, census_file, name)