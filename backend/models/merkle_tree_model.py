from tortoise import models, fields

class MerkleNode(models.Model):
    id = fields.BigIntField(primary_key=True)

    level = fields.SmallIntField(default=0) # depth del nodo nel tree
    node_index = fields.BigIntegerField() # posizione del nodo in quel level

    value = fields.CharField(null=False, max_length=66) # commitment per level = 0 e hash per level > 1

    tree_id = fields.ForeignKeyField("models.MerkleTree", related_name="tree_nodes", on_delete=fields.RESTRICT)

    class Meta:
        table = "merkle_node"
        unique_together = (("tree_id", "level", "node_index"),)

class MerkleTree(models.Model):
    id = fields.IntField(primary_key=True)

    depth = fields.SmallIntField(null=True) # dipende dal numero degli aventi al diritto al voto nel censimento
    leaves_count = fields.IntField(default=0) # numero di leaves nel tree
    merkle_root = fields.CharField(max_length=66) # valore utilizzato dallo Smart Contract per verificare se la ZKP inviata dall'elettore è valida

    class Meta:
        table = "merkle_tree"