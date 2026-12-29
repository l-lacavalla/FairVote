from tortoise import models, fields
from enum import Enum

class ElectionType(str, Enum):
    MUNICIPAL = "municipal"
    REGIONAL = "regional"
    NATIONAL = "national"
    REFERENDUM = "referendum"

class ElectionStatus(str, Enum):
    OPEN = "open"
    CLOSE = "close"
    DRAFT = "draft" # prima dell'apertura del seggio per consentire di registrarsi

class Election(models.Model):
    id = fields.UUIDField(primary_key=True) # Vedere meglio

    type = fields.CharEnumField(ElectionType) # può assumere solo uno dei valori di ElectionType
    name = fields.CharField(max_length=255, null=True) # nel caso di type = regional || municipal
    description = fields.TextField()
    
    status = fields.CharEnumField(ElectionStatus, default = ElectionStatus.DRAFT)
    voting_start = fields.DateTimeField() # passa status da draft a open
    voting_end = fields.DateTimeField() # passa status da open a closed

    candidates = fields.JSONField(default=list)

    eligible_count = fields.IntField(default=0) # numero di quanti hanno votato (non registrato)
    published_leaves = fields.IntField(default=0) # numero di foglie che può solo aumentare
    published_root = fields.CharField(null=True, max_length=66) # root del merkle_tree pubblicato sulla blockchain a chiusura del seggio
    archive_hash = fields.CharField(null=True, max_length=64) # hash di tutte le leaves del merkle tree pubblicato sulla blockchain a chiusura del seggio

    tree_id = fields.OneToOneField("models.MerkleTree", related_name="election", on_delete=fields.RESTRICT)

    class Meta:
        table = "elections"