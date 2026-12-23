from fastapi import FastAPI, UploadFile, File, Form, HTTPException # Per catturare gli errori
from tortoise.exceptions import IntegrityError
from datetime import datetime, timezone
from pathlib import Path
import shutil

from models.election_model import Election
from controllers.merkle_tree_controller import create_tree



def count_voters(census_file: UploadFile, skip_header: bool = False):
    """Calcolare il numero di elettori aventi diritto voto nell'elezione"""
    count = 0

    for idx, raw_line in enumerate(census_file.file):
        if skip_header and idx == 0: # si pone skip_heade = True se il file presenta un titolo
            continue
        if raw_line.strip(): # permette di ignorare le righe vuote nel file
            count += 1

    census_file.file.seek(0) # Serve per tornare all'inizio del file per salvarlo

    return count

def save_census(census_file: UploadFile, election_id: str, skip_header: bool = False):
    """Salva il file in un path del server"""
    destination = Path("files") / f"{election_id}.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    
    with destination.open("wb") as buffer:
        shutil.copyfileobj(census_file.file, buffer)



async def create_election(
        type: str = Form(),
        description: str = Form(),
        voting_start: str = Form(),
        voting_end: str = Form(),
        census_file: UploadFile = File(),
        name: str | None = Form(None)
    ):
    """Creazione election e upload del Censimento da parte di un funzionario pubblico"""
    
    # Controlla che il file .csv sia stato caricato e che sia con l'estensione corretta
    if not census_file.filename or not census_file.filename.endswith(".csv"):
        raise HTTPException(status_code = 400, detail="Census file not uploaded or it doesn't end with '.csv'.")

    n_eligible_voters = count_voters(census_file)
    
    try:
        if (type!="" and description!="" and voting_start!="" and voting_end!=""):
            tree = await create_tree(n_eligible_voters)
            if (type=="national" or type=="referendum"):
                election = await Election.create(
                    type = type,
                    description = description,
                    voting_start = voting_start,
                    voting_end = voting_end,
                    eligible_count = n_eligible_voters,
                    tree_id = tree,
                )
            else:
                if (name!=""):
                    election = await Election.create(
                        type = type,
                        name = name,
                        description = description,
                        voting_start = voting_start, # TIMESTAMP: '2026-12-21 15:30:54+02'
                        voting_end = voting_end,
                        eligible_count = n_eligible_voters,
                        tree_id = tree,
                    )

            save_census(census_file, str(election.id))
            
            return election
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Missing value in input data.")



async def update_election_status():
    """Aggiorna lo status dell'election in automatico quando la data corrente corrisponde a voting_start o a voting_end"""
    current_date = datetime.now(timezone.utc)

    # voting_start__lte e voting_end__lte ho aggiunto __lte per dire minore o uguale
    await Election.filter(
        status="draft",
        voting_start__lte = current_date
    ).update(status="open")

    await Election.filter(
        status="open",
        voting_end__lte = current_date
    ).update(status="close")