import pytest, io
from pydantic import ValidationError
from datetime import datetime, timedelta, timezone
from fastapi import UploadFile
from pathlib import Path

from controllers.election_controller import create_election, update_election_status, get_election
from controllers.voter_controller import registrate_to_elections, compute_voter_hash

async def test_registrate_voter(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("IDENTITY_HMAC_KEY", "test-secret-key")

    now = datetime.now(timezone.utc)

    csv_content1 = b"voter_hash_1\nLCVLCU03D69A669C\nvoter_hash_3\n"
    fake_file1 = UploadFile(filename="censimento.csv", file=io.BytesIO(csv_content1))

    csv_content2 = b"voter_hash_1\nvoter_hash_2\nLCVLCU80A01A669K\n"
    fake_file2 = UploadFile(filename="censimento.csv", file=io.BytesIO(csv_content2))

    csv_content3 = b"voter_hash_1\nLCVLCU03D69A669C\nLCVLCU80A01A669K\n"
    fake_file3 = UploadFile(filename="censimento.csv", file=io.BytesIO(csv_content3))

    future = await create_election(
        type="national",
        description="future",
        voting_start=(now + timedelta(hours=1)).isoformat(),
        voting_end=(now + timedelta(days=1)).isoformat(),
        census_file=fake_file1
    )
    await future.save()

    ongoing = await create_election(
        type="regional",
        name="Puglia",
        description="ongoing",
        voting_start=(now - timedelta(minutes=1)).isoformat(),
        voting_end=(now + timedelta(minutes=40)).isoformat(),
        census_file=fake_file2
    )
    await ongoing.save()
        
    finished = await create_election(
        type="municipal",
        name="Barletta",
        description="finished",
        voting_start=(now - timedelta(minutes=40)).isoformat(),
        voting_end = (now - timedelta(minutes=5)).isoformat(),
        census_file=fake_file3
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

    assert (Path("files") / f"{future.id}.csv").exists()
    assert (Path("files") / f"{ongoing.id}.csv").exists()

    assert not (Path("files") / f"{finished.id}.csv").exists()
    assert (Path("archive") / f"{finished.id}_leaves.txt").exists()
    assert finished.archive_hash

    registerd_ids1 = await registrate_to_elections(compute_voter_hash("LCVLCU03D69A669C"), "0x" + "1" * 64)
    registerd_ids2 = await registrate_to_elections(compute_voter_hash("LCVLCU80A01A669K"), "0x" + "2" * 64)

    assert registerd_ids1 == [future.id]
    assert registerd_ids2 == [ongoing.id]

    elections1 = []

    for e_id in registerd_ids1:
        election = await get_election(e_id, compute_voter_hash("LCVLCU03D69A669C"))

        if election != None:
            elections1.append(election)

    assert elections1 == [future]