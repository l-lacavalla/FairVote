from tortoise import models, fields

class VoterElection(models.Model):
    id = fields.IntField(primary_key=True)

    # uso ForeignKeyField(model_a_cui_punta, nome_della_relazione, evento_all'eliminazione_del_record)
    election_id = fields.ForeignKeyField("models.Election", related_name="voter_election", on_delete=fields.RESTRICT)
    voter_hash = fields.CharField(max_length=64)

    is_registered = fields.BooleanField(default=False)

    class Meta:
        table = "voter_elections"
        unique_together = (("voter_hash", "election_id"))