# voting/views.py
import re
from django.shortcuts import render, redirect
from django.views import View
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.db import transaction, IntegrityError
from django.http import JsonResponse

from accounts.decorators import login_required, not_voted_required
from voting.models import AlumniProfile, Candidate, Vote


# ─── Helpers ────────────────────────────────────────────────────────────────

def get_logged_in_user(request):
    from accounts.models import User
    try:
        return User.objects.get(id=request.session['user_id'])
    except (User.DoesNotExist, KeyError):
        return None


# ─── Alumni Lookup ───────────────────────────────────────────────────────────

@method_decorator(login_required, name='dispatch')
@method_decorator(not_voted_required, name='dispatch')
class AlumniLookupView(View):
    template_name = 'voting/alumni_lookup.html'

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        alumni_id_input = request.POST.get('alumni_id', '').strip()
        committee_year  = request.POST.get('committee_year', '').strip()

        pattern = r'^2026\d+$'
        if not re.match(pattern, alumni_id_input):
            messages.error(
                request,
                'Invalid Alumni ID format. Must start with 2026 followed by digits (e.g. 20261234).'
            )
            return render(request, self.template_name, {
                'alumni_id': alumni_id_input,
                'committee_year': committee_year,
            })

        membership_id = alumni_id_input[4:]

        try:
            profile = AlumniProfile.objects.get(membership_id=membership_id)
        except AlumniProfile.DoesNotExist:
            messages.error(
                request,
                f'No alumni profile found for ID: {alumni_id_input}. '
                'Please check your ID or contact the administrator.'
            )
            return render(request, self.template_name, {
                'alumni_id': alumni_id_input,
                'committee_year': committee_year,
            })

        request.session['alumni_profile_id'] = profile.id
        return redirect('voting:profile_card')


# ─── Profile Card ────────────────────────────────────────────────────────────

@method_decorator(login_required, name='dispatch')
@method_decorator(not_voted_required, name='dispatch')
class ProfileCardView(View):
    template_name = 'voting/profile_card.html'

    def get(self, request):
        profile_id = request.session.get('alumni_profile_id')
        if not profile_id:
            messages.error(request, 'Please enter your Alumni ID first.')
            return redirect('voting:alumni_lookup')

        try:
            profile = AlumniProfile.objects.get(id=profile_id)
        except AlumniProfile.DoesNotExist:
            messages.error(request, 'Profile not found. Please try again.')
            return redirect('voting:alumni_lookup')

        return render(request, self.template_name, {
            'profile': profile,
            'user_email': request.session.get('user_email'),
        })


# ─── Ballot ──────────────────────────────────────────────────────────────────

@method_decorator(login_required, name='dispatch')
@method_decorator(not_voted_required, name='dispatch')
class BallotView(View):
    template_name = 'voting/ballot.html'

    def get(self, request):
        # Must have completed profile step
        if not request.session.get('alumni_profile_id'):
            return redirect('voting:alumni_lookup')

        chairs     = Candidate.objects.filter(position_type='CHAIR')
        secretaries = Candidate.objects.filter(position_type='SECRETARY')
        treasurers  = Candidate.objects.filter(position_type='TREASURER')

        return render(request, self.template_name, {
            'chairs':      chairs,
            'secretaries': secretaries,
            'treasurers':  treasurers,
        })

    def post(self, request):
        if not request.session.get('alumni_profile_id'):
            return redirect('voting:alumni_lookup')

        user = get_logged_in_user(request)
        if not user:
            return redirect('accounts:login')

        if user.has_voted:
            return redirect('voting:already_voted')

        # Extract single votes from POST
        chair_vote     = request.POST.get('chair', '').strip()
        secretary_vote = request.POST.get('secretary', '').strip()
        treasurer_vote = request.POST.get('treasurer', '').strip()

        # Validate all positions selected
        errors = []
        if not chair_vote:
            errors.append('Please select a candidate for Chair.')
        if not secretary_vote:
            errors.append('Please select a candidate for Secretary.')
        if not treasurer_vote:
            errors.append('Please select a candidate for Treasurer.')

        if errors:
            chairs      = Candidate.objects.filter(position_type='CHAIR')
            secretaries = Candidate.objects.filter(position_type='SECRETARY')
            treasurers  = Candidate.objects.filter(position_type='TREASURER')
            for error in errors:
                messages.error(request, error)
            return render(request, self.template_name, {
                'chairs':           chairs,
                'secretaries':      secretaries,
                'treasurers':       treasurers,
                'selected_chair':     chair_vote,
                'selected_secretary': secretary_vote,
                'selected_treasurer': treasurer_vote,
            })

        # Validate candidate IDs are real integers
        all_vote_ids = [chair_vote, secretary_vote, treasurer_vote]
        try:
            all_vote_ids = [int(v) for v in all_vote_ids]
        except ValueError:
            messages.error(request, 'Invalid vote data. Please try again.')
            return redirect('voting:ballot')

        valid_candidates = Candidate.objects.filter(id__in=all_vote_ids)
        if valid_candidates.count() != 3:
            messages.error(request, 'One or more invalid candidates selected.')
            return redirect('voting:ballot')

        # Save votes atomically
        try:
            with transaction.atomic():
                for candidate_id in all_vote_ids:
                    Vote.objects.create(
                        user=user,
                        candidate_id=candidate_id
                    )
                user.has_voted = True
                user.save(update_fields=['has_voted'])

        except IntegrityError:
            messages.error(request, 'Duplicate vote detected. Your vote was not counted.')
            return redirect('voting:ballot')

        request.session.pop('alumni_profile_id', None)
        return redirect('voting:success')


# ─── Success ─────────────────────────────────────────────────────────────────

def vote_success(request):
    return render(request, 'voting/success.html')


# ─── Already Voted ────────────────────────────────────────────────────────────

def already_voted(request):
    return render(request, 'voting/already_voted.html')


# ─── Live Vote Count (AJAX) ───────────────────────────────────────────────────

def vote_counts(request):
    candidates = Candidate.objects.all()
    data = {}
    for candidate in candidates:
        data[candidate.id] = {
            'name':          candidate.name,
            'position_type': candidate.position_type,
            'votes':         Vote.objects.filter(candidate=candidate).count(),
        }
    return JsonResponse(data)


# ─── Debug (remove after testing) ────────────────────────────────────────────

def debug_profiles(request):
    profiles = list(AlumniProfile.objects.values('id', 'membership_id', 'name'))
    return JsonResponse({'profiles': profiles})


# ─── Live Results Page ────────────────────────────────────────────────────────

def vote_counts_page(request):
    return render(request, 'voting/live_results.html')