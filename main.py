from fastapi import FastAPI
from contextlib import asynccontextmanager

from controller.DBController import db_con, db_close

# Avvio/Chiusura dell'applicazione e del DB
@asynccontextmanager
async def lifespan(app: FastAPI):
    await db_con()

    print("Server started successfully.")
    
    yield

    await db_close()

    print("Server stopped.")

app = FastAPI(lifespan = lifespan)