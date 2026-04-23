# voting/urls.py
from django.urls import path
from voting.views import (
    AlumniLookupView, ProfileCardView, BallotView,
    vote_success, already_voted, vote_counts, debug_profiles,
    vote_counts_page
)

app_name = 'voting'

urlpatterns = [
    path('',            AlumniLookupView.as_view(), name='alumni_lookup'),
    path('profile/',    ProfileCardView.as_view(),  name='profile_card'),
    path('ballot/',     BallotView.as_view(),        name='ballot'),
    path('success/',    vote_success,                name='success'),
    path('voted/',      already_voted,               name='already_voted'),
    path('results/',      vote_counts_page,            name='vote_counts_page'),
    path('api/counts/', vote_counts,                 name='vote_counts'),
    path('debug/',      debug_profiles,              name='debug'),
]