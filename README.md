# FairVote

Sistema di e-voting ibrido **off-chain / on-chain** basato su autenticazione **CIE (OIDC)**, **Merkle Tree Poseidon** e prove **ZK-SNARK (Groth16)** su rete EVM locale (**Hardhat**).

## Architettura

- **Frontend (`React` + `Vite` + `SnarkJS`)**: interfaccia utente, generazione locale di `secret`/`nullifier` (`localStorage`), calcolo del `commitment` e generazione client-side delle prove Groth16 (`vote.wasm`, `vote_final.zkey`).
- **Backend / Proxy (`FastAPI` + `web3.py` + `APScheduler`)**: autenticazione OIDC, gestione censimento CSV, costruzione/aggiornamento del Merkle Tree, inoltro anonimo delle transazioni (`Proxy Pattern`) e notifiche push in tempo reale via **Server-Sent Events** (`Observer Pattern`).
- **Database Off-Chain (`PostgreSQL` + `Tortoise ORM`)**: tabelle `elections`, `voter_elections`, `merkle_tree`, `merkle_node`. A chiusura del seggio i record di `voter_elections`, i nodi interni e il CSV vengono eliminati per preservare l'anonimato.
- **Blockchain (`Hardhat` + `Solidity`)**: `FairVote.sol` (stato elezioni, `merkleRoot`, `usedNullifiers`, conteggi e evento `VoteCasted`) e `Groth16Verifier` (`Verifier.sol`, generato da `vote.circom`).

## Prerequisiti

- Node.js 18+ e npm
- Python 3.11+
- PostgreSQL (oppure Docker & Docker Compose)

## Configurazione e Avvio

### 1. Variabili d'ambiente (`.env` nel backend)
Configura le variabili richieste da `main.py`, `DBController.py`, `oidc.py` e `blockchain_controller.py`:
- `FRONTEND_URL` (es. `http://localhost:5173`)
- `SESSION_SECRET`
- `IDENTITY_HMAC_KEY`
- `DB_USERNAME`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`
- `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `OIDC_REDIRECT_URI` (opzionale: `OIDC_PUBLIC_ISSUER`, `OIDC_METADATA_URL`)
- `BLOCKCHAIN_RPC_URL` (default `http://127.0.0.1:8545`)
- `BLOCKCHAIN_DEPLOYED_PATH` (default `blockchain/deployed.json`)
- `ZK_TREE_DEPTH` (default `4`, max $2^4 = 16$ foglie per la PoC)

### 2. Avvio manuale dei servizi
1. **Blockchain locale (Hardhat):**
   ```bash
   cd blockchain
   npm install
   npx hardhat node