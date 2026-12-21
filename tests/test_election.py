import pytest
from pydantic import ValidationError
from datetime import datetime, timedelta, timezone

from controllers.election_controller import create_election, update_election_status
from controllers.merkle_tree_controller import create_tree
from models.election_model import Election
from models.merkle_tree_model import MerkleNode, MerkleTree
from models.voter_election_model import VoterElection


async def test_create_election():
    """
    election = await create_election(type = "regional", description="test", voting_start="2026-12-21T15:30:54+01:00", voting_end="2026-12-23T15:30:54+01:00", name="Barletta")

    saved = await Election.get(id=election.id).prefetch_related("tree_id")
    assert saved.name == "Barletta"
    assert saved.eligible_count == 0
    assert saved.tree_id.depth == 17
    """

    now = datetime.now(timezone.utc)

    future = await create_election(
        type="national",
        description="future",
        voting_start=(now + timedelta(hours=1)).isoformat(),
        voting_end=(now + timedelta(days=1)).isoformat(),
    )
    await future.save()

    ongoing = await create_election(
            type="regional",
            name="Puglia",
            description="ongoing",
            voting_start=(now - timedelta(minutes=1)).isoformat(),
            voting_end=(now + timedelta(minutes=40)).isoformat(),
        )
    await ongoing.save()

    finished = await create_election(
            type="municipal",
            name="Barletta",
            description="finished",
            voting_start=(now - timedelta(minutes=40)).isoformat(),
            voting_end = (now - timedelta(minutes=5)).isoformat(),
        )
    finished.status = "open"
    await finished.save()

    await update_election_status()

    await future.refresh_from_db()
    await ongoing.refresh_from_db()
    await finished.refresh_from_db()

    assert future.status == "draft"
    assert ongoing.status == "open"
    assert finished.status == "close"