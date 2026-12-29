import asyncio
from contextlib import asynccontextmanager
import os

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from controllers.DBController import db_con, db_close
from controllers.blockchain_controller import (
    poll_vote_casted_events,
    sync_open_elections_to_chain,
)
from controllers.election_controller import update_election_status
from routes.auth_router import router as auth_router
from routes.election_router import router as election_router
from routes.voter_router import router as voter_router

load_dotenv()

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# Inizializzazione dell'object che ogni tot di tempo esegue la funzione di controllo sullo status delle elections
scheduler = AsyncIOScheduler()


# Avvio/Chiusura dell'applicazione e del DB
@asynccontextmanager
async def lifespan(app: FastAPI):
    await db_con()
    print("Server started successfully.")

    scheduler.add_job(update_election_status, "interval", seconds=60)
    scheduler.add_job(sync_open_elections_to_chain, "interval", seconds=60)
    scheduler.start()
    print("Scheduler started successfully.")

    stop_event = asyncio.Event()
    listener_task = asyncio.create_task(poll_vote_casted_events(stop_event))

    try:
        yield
    finally:
        stop_event.set()
        await listener_task
        scheduler.shutdown()
        await db_close()
        print("Server stopped.")


app = FastAPI(lifespan=lifespan)

app.add_middleware(SessionMiddleware, secret_key=os.environ["SESSION_SECRET"], same_site="lax", https_only=False, max_age=1800)
app.add_middleware(CORSMiddleware, allow_origins=[FRONTEND_URL], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

app.include_router(auth_router)
app.include_router(voter_router)
app.include_router(election_router)
