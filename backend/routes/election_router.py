import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from controllers.blockchain_controller import (
    get_onchain_results,
    relay_vote,
    vote_event_subject,
)
from controllers.election_controller import create_election, get_election
from controllers.merkle_tree_controller import get_merkle_proof
from dependences.auth_dependence import require_login
from dependences.voter_dependence import is_registered
from models.election_model import Election

router = APIRouter(prefix="/election", tags=["election"])


class VoteIn(BaseModel):
    pA: list[str | int]
    pB: list[list[str | int]]
    pC: list[str | int]
    nullifierHash: str | int
    voteCode: int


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
async def election_detail(e_id: UUID, voter_hash: str = Depends(require_login)):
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


@router.get("/{e_id}/merkle-proof")
async def election_merkle_proof(
    e_id: UUID,
    commitment: str = Query(..., min_length=1),
    voter_hash: str = Depends(require_login),
):
    """Restituisce pathElements, pathIndices e root per generare la prova ZK nel browser."""
    election = await Election.get_or_none(id=e_id)
    if election is None:
        raise HTTPException(404, "Election not found.")
    if not await is_registered(str(e_id), voter_hash):
        raise HTTPException(403, "Voter is not registered for this election.")
    if election.status != "open":
        raise HTTPException(409, "Election is not open.")

    return await get_merkle_proof(election.tree_id_id, commitment)


@router.post("/{e_id}/vote")
async def cast_vote_proxy(e_id: UUID, body: VoteIn):
    """Proxy Pattern: riceve la prova ZK anonima e inoltra la transazione allo Smart Contract."""
    election = await Election.get_or_none(id=e_id)
    if election is None:
        raise HTTPException(404, "Election not found.")
    if election.status != "open":
        raise HTTPException(409, "Election is not open.")

    return await relay_vote(
        election=election,
        pA=body.pA,
        pB=body.pB,
        pC=body.pC,
        nullifier_hash=body.nullifierHash,
        vote_code=body.voteCode,
    )


@router.get("/{e_id}/events")
async def election_events(e_id: UUID):
    """Observer Pattern (SSE): invia in push gli eventi VoteCasted confermati on-chain."""
    election = await Election.get_or_none(id=e_id)
    if election is None:
        raise HTTPException(404, "Election not found.")

    eid_str = str(e_id)
    queue: asyncio.Queue = asyncio.Queue()
    vote_event_subject.attach(eid_str, queue)

    async def event_stream():
        try:
            yield "event: connected\ndata: {\"status\": \"listening\"}\n\n"
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"event: VoteCasted\ndata: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            vote_event_subject.detach(eid_str, queue)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/{e_id}/results")
async def election_results(e_id: UUID, voter_hash: str = Depends(require_login)):
    """Restituisce i risultati on-chain solo dopo la chiusura dell'elezione (Election Fairness)."""
    election = await Election.get_or_none(id=e_id)
    if election is None:
        raise HTTPException(404, "Election not found.")
    if election.status != "close":
        raise HTTPException(409, "Results available only after election closes.")

    return await get_onchain_results(str(e_id))
