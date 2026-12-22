from fastapi import FastAPI, UploadFile, File, Form, HTTPException # Per catturare gli errori
from tortoise.exceptions import IntegrityError
from datetime import datetime, timezone
from pathlib import Path

from models.election_model import Election
from controllers.merkle_tree_controller import create_tree

async def management_census(census_file: UploadFile, election_id: str, skip_header: bool = False):
    """Salva il file in un path del backend e restituisce il numero di elettori aventi diritto"""
    census_dir = Path("files")
    destination = census_dir / f"{election_id}.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    
    count = 0
    try:
        with destination.open("wb") as buffer:
            for idx, raw_line in enumerate(census_file.file):
                buffer.write(raw_line)
                if skip_header and idx == 0: # si pone skip_heade = True se il file presenta un titolo
                    continue
                if raw_line.strip(): # permette di ignorare le righe vuote nel file
                    count += 1
    finally:
        await census_file.close()

    # TEST
    print(destination)
    print(count)
    print(election_id)

    return count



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
    
    try:
        if (type!="" and description!="" and voting_start!="" and voting_end!=""):
            tree = await create_tree()
            if (type=="national" or type=="referendum"):
                election = await Election.create(
                    type = type,
                    description = description,
                    voting_start = voting_start,
                    voting_end = voting_end,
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
                        tree_id = tree,
                    )

            n_eligible_voters = await management_census(census_file, str(election.id))
            election.eligible_count = n_eligible_voters
            await election.save(update_fields=["eligible_count"])
            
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