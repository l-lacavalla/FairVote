'''Importo il framework FastAPI per creare come in Node.js app che gestirà tutte le richieste http'''
from fastapi import FastAPI
from controller.DBController import dbCon, dbDisconnect
from contextlib import asynccontextmanager # Serve per gestire await in lifespan

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eseguito all'avvio del server"""

    await dbCon()

    print("Server started successfully.")

    yield # Fondamentale nelle async functions e svolge una funzione simile al middleware
    await dbDisconnect() 
    print("Server stopped.")

app = FastAPI(lifespan=lifespan)

# Non indico qui la porta perchè con uvicorn la si specifica quando si avvia il backend