# voting/models.py
from django.db import models
from accounts.models import User


class AlumniProfile(models.Model):
    membership_id  = models.CharField(max_length=20, unique=True)
    name           = models.CharField(max_length=100)
    batch          = models.CharField(max_length=20)
    position       = models.CharField(max_length=100)
    committee_year = models.CharField(max_length=20)
    image          = models.ImageField(upload_to='alumni/', blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.membership_id})"

    def get_alumni_id(self):
        """Returns the full Alumni ID in format 2026{membership_id}"""
        return f"2026{self.membership_id}"


class Candidate(models.Model):
    class PositionType(models.TextChoices):
        CHAIR     = 'CHAIR',     'Chair'
        SECRETARY = 'SECRETARY', 'Secretary'
        TREASURER = 'TREASURER', 'Treasurer'

    name          = models.CharField(max_length=100)
    position_type = models.CharField(max_length=20, choices=PositionType.choices)
    bio           = models.TextField(blank=True)
    image         = models.ImageField(upload_to='candidates/', blank=True, null=True)

    def __str__(self):
        return f"{self.name} — {self.position_type}"


class Vote(models.Model):
    user      = models.ForeignKey(User, on_delete=models.CASCADE)
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE)
    cast_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'candidate')

    def __str__(self):
        return f"{self.user.email} → {self.candidate.name}"