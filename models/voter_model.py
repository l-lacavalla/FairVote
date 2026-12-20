from tortoise import fields, models

class Voter(models.Model):
    id = fields.CharField(pk=True) # Hash(Codice_Fiscale, Segreto_Server)

    class Meta:
        table = "voters"