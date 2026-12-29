import os # Serve per leggere dal file .env le variabili d'ambiente

from tortoise import Tortoise
from dotenv import load_dotenv

load_dotenv() # Carico le variabili d'ambiente

DB_USERNAME = os.getenv("DB_USERNAME")
DB_PASSWORD = os.getenv("DB_PASSWORD")

DATABASE_CONFIG = {
    "connections": {
        "default": f"postgres://{DB_USERNAME}:{DB_PASSWORD}@localhost:5432/fairvote_db"
    },
    "apps": {
        "models": {
            "models": ["__main__"],
            "default_connection": "default",
        }
    }
}

async def dbCon():
    """Per connettersi al database"""
    await Tortoise.init(config=DATABASE_CONFIG)
    #await Tortoise.generate_schemas()
    print("Database successfully connected.")

async def dbDisconnect():
    """Per disconnettersi dal database"""
    await Tortoise.close_connections()
    print("Database successfully disconnected.")