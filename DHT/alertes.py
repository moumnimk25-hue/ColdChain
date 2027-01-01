"""Pages de réglage réservées à l'administrateur sur la machine locale."""
from secrets import compare_digest, token_urlsafe
from threading import Lock
from time import monotonic

from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from . import notifications, reglages
from .views import contexte_commun


def est_local(request):
    return (request.META.get('REMOTE_ADDR') in ('127.0.0.1','::1')
            and request.get_host().split(':',1)[0] in ('localhost', '127.0.0.1'))


@sensitive_post_parameters()
@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def alertes(request):
    if not (request.user.is_superuser and est_local(request)):
        return HttpResponseForbidden('Réglages accessibles uniquement par un administrateur sur ce PC.')
    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action == 'importer':
                piece = request.FILES.get('fichier')
                if not piece or piece.size > 65536:
                    raise reglages.Invalide('Sélectionne le fichier .env de ton ancien projet (64 Ko maximum).')
                reglages.modifier({}, piece.read(65537))
                messages.success(request, "Réglages d’alerte importés. Canaux complets activés. Aucun message de test envoyé.")
            elif action == 'sauver':
                reglages.modifier(request.POST)
                messages.success(request, 'Réglages enregistrés sur ce PC. Les changements sont immédiats.')
            elif action in ('gmail', 'telegram'):
                nom = {'gmail':'Gmail', 'telegram':'Telegram'}[action]
                if notifications.tester_canal(action):
                    messages.success(request, f'{nom} a accepté le message de test. Vérifie sa réception.')
                elif action == 'gmail':
                    messages.error(request, 'Gmail : échec du test. Vérifie Internet, les adresses et le mot de passe d’application.')
                else:
                    messages.error(request, 'Telegram : échec du test. Vérifie le jeton, le Chat ID et que tu as envoyé /start au bot.')
            else:
                return HttpResponseForbidden()
        except reglages.Invalide as erreur:
            messages.error(request, str(erreur))
        except OSError:
            messages.error(request, "Écriture impossible. Extrais le projet dans un dossier où tu peux écrire.")
        return redirect('alertes')
    conf = reglages.lire()
    contexte = contexte_commun(request.user)
    contexte.update({'gmail_pret':conf.gmail_pret, 'telegram_pret':conf.telegram_pret,
                     'gmail_actif':conf.gmail, 'telegram_actif':conf.telegram})
    reponse = render(request, 'alertes.html', contexte)
    reponse['Content-Security-Policy'] = "default-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    return reponse


# La première session est ouverte par le lanceur local UNIQUEMENT pour
# le compte qu'il vient de créer. Usage unique (120 s), jamais dans un log HTTP.
_verrou = Lock()
_invitation = None


def inviter(compte):
    global _invitation
    jeton = token_urlsafe(32)
    with _verrou:
        _invitation = (compte.pk, jeton, monotonic() + 120)
    return jeton


@sensitive_post_parameters()
@never_cache
@require_http_methods(['GET', 'POST'])
def bienvenue(request):
    global _invitation
    if not est_local(request):
        return HttpResponseForbidden()
    if request.method == 'GET':
        reponse = render(request, 'bienvenue.html')
        reponse['Referrer-Policy'] = 'same-origin'
        return reponse
    with _verrou:
        if not _invitation or monotonic() > _invitation[2] or not compare_digest(
                request.POST.get('invitation','').encode(), _invitation[1].encode()):
            return redirect('login')
        pk = _invitation[0]
        _invitation = None
    compte = get_user_model().objects.filter(pk=pk, is_active=True, is_superuser=True).first()
    if not compte:
        return redirect('login')
    login(request, compte)
    return redirect('alertes')
