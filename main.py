from fastapi import FastAPI
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from controllers.DBController import db_con, db_close
from controllers.election_controller import update_election_status


# Inizializzazione dell'object che ogni tot di tempo esegue la funzione di controllo sullo status delle elections
scheduler = AsyncIOScheduler()

# Avvio/Chiusura dell'applicazione e del DB
@asynccontextmanager
async def lifespan(app: FastAPI):
    await db_con()
    print("Server started successfully.")

    scheduler.add_job(update_election_status, "interval", seconds=60)
    scheduler.start()
    print("Scheduler started successfully.")
    
    yield

    await db_close()
    print("Server stopped.")

    scheduler.shutdown()

app = FastAPI(lifespan = lifespan)