import asyncio
import json
import os
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException
from web3 import Web3
from web3.exceptions import ContractLogicError

from controllers.merkle_tree_controller import parse_field_int
from models.election_model import Election
from models.merkle_tree_model import MerkleTree

DEFAULT_RPC_URL = os.getenv("BLOCKCHAIN_RPC_URL", "http://127.0.0.1:8545")
DEFAULT_DEPLOYED_PATH = Path(__file__).resolve().parents[2] / "blockchain" / "deployed.json"


def uuid_to_uint256(election_id: str | UUID) -> int:
    """Converte un UUID (128 bit) in intero uint256 per Solidity e Circom."""
    return int(UUID(str(election_id)))


class VoteEventSubject:
    """Subject dell'Observer Pattern: gestisce gli observer (code SSE) per gli eventi VoteCasted."""

    def __init__(self) -> None:
        self._observers: dict[str, set[asyncio.Queue]] = {}
        self._seen_txs: set[str] = set()

    def attach(self, election_id: str, queue: asyncio.Queue) -> None:
        self._observers.setdefault(election_id, set()).add(queue)

    def detach(self, election_id: str, queue: asyncio.Queue) -> None:
        subscribers = self._observers.get(election_id)
        if not subscribers:
            return
        subscribers.discard(queue)
        if not subscribers:
            self._observers.pop(election_id, None)

    async def notify(self, event: dict) -> None:
        tx_hash = event.get("tx_hash")
        eid = str(event.get("election_id"))
        dedup_key = f"{eid}:{tx_hash}:{event.get('nullifier_hash')}"
        if tx_hash and dedup_key in self._seen_txs:
            return
        if tx_hash:
            self._seen_txs.add(dedup_key)

        for queue in list(self._observers.get(eid, set())):
            await queue.put(event)


vote_event_subject = VoteEventSubject()


def _load_deployment() -> dict:
    deployed_path = Path(os.getenv("BLOCKCHAIN_DEPLOYED_PATH", str(DEFAULT_DEPLOYED_PATH)))
    if not deployed_path.exists():
        raise HTTPException(
            503,
            f"Smart contract deployment file not found at {deployed_path}. Run Hardhat deploy first.",
        )
    return json.loads(deployed_path.read_text(encoding="utf-8"))


def _get_web3_and_contract():
    deployment = _load_deployment()
    rpc_url = os.getenv("BLOCKCHAIN_RPC_URL", DEFAULT_RPC_URL)
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    if not w3.is_connected():
        raise HTTPException(503, f"Blockchain node unreachable at {rpc_url}")

    contract = w3.eth.contract(
        address=Web3.to_checksum_address(deployment["fairVoteAddress"]),
        abi=deployment["abi"],
    )
    return w3, contract


def is_blockchain_available() -> bool:
    """Verifica rapida e non bloccante per task periodici / test senza nodo Hardhat."""
    try:
        deployed_path = Path(os.getenv("BLOCKCHAIN_DEPLOYED_PATH", str(DEFAULT_DEPLOYED_PATH)))
        if not deployed_path.exists():
            return False
        rpc_url = os.getenv("BLOCKCHAIN_RPC_URL", DEFAULT_RPC_URL)
        w3 = Web3(Web3.HTTPProvider(rpc_url))
        return w3.is_connected()
    except Exception:
        return False


def _send_tx(w3: Web3, fn_call):
    private_key = os.getenv("BLOCKCHAIN_PRIVATE_KEY")
    try:
        if private_key:
            account = w3.eth.account.from_key(private_key)
            tx = fn_call.build_transaction({
                "from": account.address,
                "nonce": w3.eth.get_transaction_count(account.address),
            })
            signed = w3.eth.account.sign_transaction(tx, private_key=private_key)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
        else:
            sender = w3.eth.accounts[0]
            tx_hash = fn_call.transact({"from": sender})
        return w3.eth.wait_for_transaction_receipt(tx_hash)
    except ContractLogicError as exc:
        reason = str(exc)
        status = 409 if "already used" in reason.lower() or "already exists" in reason.lower() else 400
        raise HTTPException(status, f"Smart contract rejected transaction: {reason}")
    except Exception as exc:
        raise HTTPException(502, f"Blockchain transaction failed: {exc}")


def _sync_election_blocking(election_id: str, merkle_root_hex: str, is_open: bool) -> None:
    w3, contract = _get_web3_and_contract()
    eid_int = uuid_to_uint256(election_id)
    root_int = parse_field_int(merkle_root_hex)

    exists, chain_open, chain_root, _ = contract.functions.elections(eid_int).call()
    if not exists:
        _send_tx(w3, contract.functions.createElection(eid_int, root_int, is_open))
        return

    if root_int != 0 and chain_root != root_int:
        _send_tx(w3, contract.functions.setMerkleRoot(eid_int, root_int))

    if chain_open != is_open:
        _send_tx(w3, contract.functions.setVotingOpen(eid_int, is_open))


async def sync_election_to_chain(election: Election) -> None:
    """Sincronizza stato e merkleRoot di una singola elezione su FairVote.sol."""
    if not is_blockchain_available():
        return
    tree = await MerkleTree.get(id=election.tree_id_id)
    status_val = election.status.value if hasattr(election.status, "value") else election.status
    await asyncio.to_thread(
        _sync_election_blocking,
        str(election.id),
        tree.merkle_root,
        status_val == "open",
    )


async def sync_open_elections_to_chain() -> None:
    """Job periodico (APScheduler): aggiorna su blockchain le merkleRoot delle elezioni aperte."""
    if not is_blockchain_available():
        return
    open_elections = await Election.filter(status="open").all()
    for election in open_elections:
        try:
            await sync_election_to_chain(election)
        except Exception as exc:
            print(f"[blockchain sync] election {election.id} failed: {exc}")


def _relay_vote_blocking(
    election_id: str,
    pA: list[int],
    pB: list[list[int]],
    pC: list[int],
    nullifier_hash: int,
    vote_code: int,
) -> dict:
    w3, contract = _get_web3_and_contract()
    eid_int = uuid_to_uint256(election_id)

    receipt = _send_tx(
        w3,
        contract.functions.castVote(eid_int, pA, pB, pC, nullifier_hash, vote_code),
    )

    logs = contract.events.VoteCasted().process_receipt(receipt)
    emitted = logs[0]["args"] if logs else None

    return {
        "status": "confirmed",
        "tx_hash": receipt.transactionHash.hex(),
        "block_number": receipt.blockNumber,
        "election_id": str(election_id),
        "nullifier_hash": str(emitted["nullifierHash"] if emitted else nullifier_hash),
        "vote_code": int(emitted["voteCode"] if emitted else vote_code),
    }


async def relay_vote(
    election: Election,
    pA: list[str | int],
    pB: list[list[str | int]],
    pC: list[str | int],
    nullifier_hash: str | int,
    vote_code: int,
) -> dict:
    """Proxy Pattern: inoltra la prova ZK anonima allo Smart Contract e notifica gli Observer."""
    await sync_election_to_chain(election)

    parsed_pA = [parse_field_int(x) for x in pA]
    parsed_pB = [[parse_field_int(x) for x in row] for row in pB]
    parsed_pC = [parse_field_int(x) for x in pC]
    parsed_nullifier = parse_field_int(nullifier_hash)

    result = await asyncio.to_thread(
        _relay_vote_blocking,
        str(election.id),
        parsed_pA,
        parsed_pB,
        parsed_pC,
        parsed_nullifier,
        int(vote_code),
    )

    await vote_event_subject.notify(result)
    return result


def _get_results_blocking(election_id: str) -> list[dict]:
    _, contract = _get_web3_and_contract()
    eid_int = uuid_to_uint256(election_id)
    exists, _, _, _ = contract.functions.elections(eid_int).call()
    if not exists:
        return []
    codes, counts = contract.functions.getElectionResults(eid_int).call()
    return [{"voteCode": int(c), "count": int(cnt)} for c, cnt in zip(codes, counts)]


async def get_onchain_results(election_id: str) -> dict:
    """Legge lo scrutinio on-chain da FairVote.sol."""
    results = await asyncio.to_thread(_get_results_blocking, election_id)
    return {"election_id": str(election_id), "results": results}


async def poll_vote_casted_events(stop_event: asyncio.Event, poll_interval: float = 2.0) -> None:
    """Task in background che osserva gli eventi VoteCasted su EVM e notifica gli Observer."""
    last_block: int | None = None
    while not stop_event.is_set():
        try:
            if is_blockchain_available():
                def _fetch_logs(from_blk: int | None):
                    w3, contract = _get_web3_and_contract()
                    latest = w3.eth.block_number
                    start = latest if from_blk is None else from_blk + 1
                    if start > latest:
                        return latest, []
                    logs = contract.events.VoteCasted.get_logs(from_block=start, to_block=latest)
                    return latest, logs

                latest, logs = await asyncio.to_thread(_fetch_logs, last_block)
                last_block = latest

                for log in logs:
                    eid_int = int(log["args"]["electionId"])
                    eid_uuid = str(UUID(int=eid_int))
                    await vote_event_subject.notify({
                        "status": "confirmed",
                        "tx_hash": log["transactionHash"].hex(),
                        "block_number": log["blockNumber"],
                        "election_id": eid_uuid,
                        "nullifier_hash": str(log["args"]["nullifierHash"]),
                        "vote_code": int(log["args"]["voteCode"]),
                    })
        except Exception:
            pass

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=poll_interval)
        except asyncio.TimeoutError:
            continue
