# FairVote

Framework per backend e database:
python -m pip install fastapi uvicorn "tortoise-orm[asyncpg]" web3 pydantic
python -m pip install asyncpg
python -m pip install dotenv
python -m pip install apscheduler
python -m pip install authlib httpx itsdangerous

Avvio backend:
uvicorn main:app --port 8000

Avvio frontend:
npm run dev

Avvio docker su Shell:
docker start keycloak

OICD credenziali utente esempio:
mario.rossi
Naruto2003

LEGGI:
1) Creare una scheda per visualizzare le votazioni a cui l'elettore ha votato

2) Nella home l'utente può visualizzare le votazioni a cui è registrato e che sono appena chiuse per vedere i risultati finali?

3) Quando l'election è in status = 'open' e un elettore si collega per la prima volta ed è presente nel censimento, l'aggiornamento del valore della root del Merkle Tree nello Smart Contract viene aggiornato ogni N minuti, per evitare che venga aggiornato ad ogni richiesta diventando costoso per lo Smart Contract.