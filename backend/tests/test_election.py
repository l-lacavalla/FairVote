import pytest, io
from pydantic import ValidationError
from datetime import datetime, timedelta, timezone
from fastapi import UploadFile
from pathlib import Path

from controllers.election_controller import create_election, update_election_status
from controllers.merkle_tree_controller import create_tree
from models.election_model import Election
from models.merkle_tree_model import MerkleNode, MerkleTree
from models.voter_election_model import VoterElection


async def test_create_election():
    now = datetime.now(timezone.utc)

    csv_content = b"voter_hash_1\nvoter_hash_2\nvoter_hash_3\n"
    fake_file = UploadFile(
        filename="censimento.csv",
        file=io.BytesIO(csv_content),
    )

    election = await create_election(
        type="national",
        description="election",
        voting_start=(now + timedelta(hours=1)).isoformat(),
        voting_end=(now + timedelta(days=1)).isoformat(),
        census_file=fake_file
    )
    await election.save()

    await update_election_status()
    await election.refresh_from_db()
    assert election.status == "draft"

    expected_path = Path("files") / f"{election.id}.csv"
    assert expected_path.exists()
    assert expected_path.read_bytes() == csv_content

    # Rimuove il file creato dal test
    expected_path.unlink()

async def test_update_election_status():
    
    now = datetime.now(timezone.utc)
    
    csv_content = b"voter_hash_1\nvoter_hash_2\nvoter_hash_3\n"
    fake_file = UploadFile(
        filename="censimento.csv",
        file=io.BytesIO(csv_content),
    )
    
    future = await create_election(
        type="national",
        description="future",
        voting_start=(now + timedelta(hours=1)).isoformat(),
        voting_end=(now + timedelta(days=1)).isoformat(),
        census_file=fake_file
    )
    await future.save()
    
    """
    ongoing = await create_election(
        type="regional",
        name="Puglia",
        description="ongoing",
        voting_start=(now - timedelta(minutes=1)).isoformat(),
        voting_end=(now + timedelta(minutes=40)).isoformat(),
        census_file=fake_file
    )
    await ongoing.save()
    
    finished = await create_election(
        type="municipal",
        name="Barletta",
        description="finished",
        voting_start=(now - timedelta(minutes=40)).isoformat(),
        voting_end = (now - timedelta(minutes=5)).isoformat(),
        census_file=fake_file
    )
    finished.status = "open"
    await finished.save()
    """
    
    await update_election_status()
    
    await future.refresh_from_db()
    #await ongoing.refresh_from_db()
    #await finished.refresh_from_db()

    assert future.status == "draft"
    #assert ongoing.status == "open"
    #assert finished.status == "close"
    
    expected_path = Path("files") / f"{future.id}.csv"
    #expected_path = Path("files") / f"{ongoing.id}.csv"
    #expected_path = Path("files") / f"{finished.id}.csv"
    assert expected_path.exists()
    assert expected_path.read_bytes() == csv_content
    
    expected_path.unlink()