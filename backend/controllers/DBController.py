import os # Serve per ricavare le variabili d'ambiente dal file .env
from urllib.parse import quote_plus
from tortoise import Tortoise # Framework per PostgreSQL
from dotenv import load_dotenv # Serve per la lettura del file .env

load_dotenv()

DB_USERNAME = os.getenv("DB_USERNAME", "postgres")
DB_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "fairvote_db")

DATABASE_CONFIG = {
    "connections": {
        "default": f"postgres://{DB_USERNAME}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    },
    "apps": {
        "models": {
            "models": [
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
    await Tortoise.init(config=DATABASE_CONFIG, _enable_global_fallback=True)
    await Tortoise.generate_schemas()
    print("Database successfully connected.")

async def db_close():
    """Chisura della connessione al database"""
    await Tortoise.close_connections()
    print("Database successfully closed.")
