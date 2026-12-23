from fastapi import HTTPException
from tortoise.transactions import in_transaction
from circomlibpy.poseidon import PoseidonHash
from models.merkle_tree_model import MerkleNode, MerkleTree
from models.voter_election_model import VoterElection
import math

poseidon = PoseidonHash()
EMPTY_LEAF = 0 # valore di una leaf vuota al livello = 0, ovvero il livello in cui vengono inseriti tutti i commitment dei voter

def compute_zeros(depth: int):
    """Calcolo della root dell'empty tree"""
    zeros = [EMPTY_LEAF] # hash ottenuto da un nodo quando entrambi i figli sono empty
    
    for _ in range(depth):
        # in questo caso dell'empty tree, dato che sappiamo che per un sub_tree entrambi i figli sono empty, prendiamo il valore zeros del livello precedente, indistintamente dalla posizione
        zeros.append(poseidon.hash(2, [zeros[-1], zeros[-1]]))

    return zeros

def to_hex(value: int):
    """Per trasformare il valore int hashato in una string di 66 caratteri"""
    return f"0x{value:064x}"

async def compute_parent_value(tree: MerkleTree, level: int, index: int, current: int, zeros: list[int]):
    # con index ^ 1 (^ operatore XOR bit a bit) inverte l'ultimo bit per prendere il nodo fratello di quello corrente 
    sibling = await MerkleNode.get_or_none(tree_id = tree, level = level, node_index = index ^ 1)
    
    # prendo il valore del nodo fratello
    if sibling is not None:
        sibling_val = int(sibling.value, 16)
    else:
        sibling_val = zeros[level]
    
    # calcolo il nuovo value del parent node
        if index % 2 == 0: # Nota: fratello dx ha numero dispari
            parent_val = poseidon.hash(2, [current, sibling_val])
        else:
            parent_val = poseidon.hash(2, [sibling_val, current])
    
    return parent_val



async def create_tree(n_leaves: int):
    """Creazione del record Merkle Tree"""
    if n_leaves <= 0:
        raise HTTPException(409, "Error to insert input values.")
    depth = math.ceil(math.log2(n_leaves))

    zeros = compute_zeros(depth) # viene passata la lista con tutti i valori intermedi sino alla root

    tree = await MerkleTree.create(
        depth = depth,
        merkle_root = to_hex(zeros[depth]) # passo il valore della root che è al livello = depth
    )

    return tree



async def create_node(tree_id: int, commitment: str):
    """Crea la foglia, aggiorna i nodi superiori e la root"""
    async with in_transaction(): # blocca il tree per evitare che vengano creati due foglie con lo stesso indice
        tree = await MerkleTree.get(id=tree_id)

        if tree.leaves_count >= 2 ** tree.depth:
            raise HTTPException(409, "Merkle tree is full")

        zeros = compute_zeros(tree.depth)
        index = tree.leaves_count # la prima foglia ha indice 0
        current = int(commitment, 16) # poichè commitment è una string e Poseidon lavora solo con dati di tipo int, lo trasformo in un numero in base 16

        for level in range(tree.depth):
            # 
            await MerkleNode.update_or_create(
                tree_id = tree,
                level = level,
                node_index = index,
                defaults = {"value": to_hex(current)} # questo comando dice che se trova una corrispondenza con quei valori di tree_id, level e node_index aggiorna, altrimenti crea un record 
            )

            parent_val = await compute_parent_value(tree, level, index, current, zeros)

            current = parent_val
            index = index // 2 # calcolo l'index del parent node - Nota: ad ogni livello si riparte dall'index 0

        tree.leaves_count += 1
        tree.merkle_root = to_hex(current)
        await tree.save(update_fields=["leaves_count", "merkle_root"])