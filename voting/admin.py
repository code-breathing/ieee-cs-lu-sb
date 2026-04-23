# voting/admin.py
from django.contrib import admin
from voting.models import AlumniProfile, Candidate, Vote

@admin.register(AlumniProfile)
class AlumniProfileAdmin(admin.ModelAdmin):
    list_display = ['name', 'membership_id', 'batch', 'position', 'committee_year']
    search_fields = ['name', 'membership_id']

@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ['name', 'position_type']

@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ['user', 'candidate', 'cast_at']