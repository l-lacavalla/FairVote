import os # Serve per ricavare le variabili d'ambiente dal file .env
from tortoise import Tortoise # Framework per PostgreSQL
from dotenv import load_dotenv # Serve per la lettura del file .env

load_dotenv()

DB_USERNAME = os.getenv("DB_USERNAME")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

DATABASE_CONFIG = {
    "connections": {
        "default": f"postgres://{DB_USERNAME}:{DB_PASSWORD}@localhost:5432/{DB_NAME}"
    },
    "apps": {
        "models": {
            "models": [
                "models.voter_model",
                "models.election_model",
                "models.merkle_tree_model",
                "models.voter_election_model"
            ],
            "default_connection": "default",
        }
    }
}

async def db_con():
    """Connessione al database"""
    await Tortoise.init(config=DATABASE_CONFIG)
    await Tortoise.generate_schemas()
    print("Database successfully connected.")

async def db_close():
    """Chisura della connessione al database"""
    await Tortoise.close_connections()
    print("Database successfully closed.")