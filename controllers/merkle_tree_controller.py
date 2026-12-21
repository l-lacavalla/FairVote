from fastapi import HTTPException # Per catturare gli errori
from tortoise.exceptions import IntegrityError
from models.merkle_tree_model import MerkleNode, MerkleTree
import math

async def create_tree():
    """Inizializzazione del Merkle Tree"""
    n = 80000 # sarebbero il numero di elettori che voglio ricavare dal file del censimento

    depth = math.ceil(math.log2(n)) # ricavo la profondità dell'albero considerando che ogni nodo ha 2 figli

    # ho cambiato id da int a UUID
    tree = await MerkleTree.create(
        depth = depth,
    )

    return tree