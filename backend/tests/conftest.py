import os
from urllib.parse import quote_plus
import pytest_asyncio
from dotenv import load_dotenv
from tortoise import Tortoise

load_dotenv()
os.environ["IDENTITY_HMAC_KEY"] = "chiave-di-prova"          # chiave finta: mai quella vera nei test

DB_URL = (f"postgres://{os.environ['DB_USERNAME']}:{quote_plus(os.environ['DB_PASSWORD'])}"
          f"@localhost:5432/fairvote_db")
MODULES = ["models.merkle_tree_model", "models.election_model", "models.voter_election_model"]


@pytest_asyncio.fixture(autouse=True)
async def db():
    await Tortoise.init(db_url=DB_URL, modules={"models": MODULES})
    await Tortoise.generate_schemas()                  # crea le tabelle se mancano

    # pulizia all'INIZIO di ogni test (ordine: prima le tabelle che dipendono dalle altre)
    from models.voter_election_model import VoterElection
    from models.election_model import Election
    from models.merkle_tree_model import MerkleNode, MerkleTree
    for model in (VoterElection, Election, MerkleNode, MerkleTree):
        await model.all().delete()

    yield                                              # qui gira il test
    await Tortoise.close_connections()