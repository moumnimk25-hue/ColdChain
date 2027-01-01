import csv
import json
from datetime import datetime, timedelta
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from urllib.parse import urlencode
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from django.conf import settings
from .models import CommandeLed, Dht11, Incident, Operateur, ParametresFroid
from .mqtt import publier_commande_led
from .services import role_visible


def lire_profil(user):
    return Operateur.objects.select_related('user').filter(user=user).first()


def contexte_commun(user):
    parametres = ParametresFroid.obtenir()
    return {
        'refrigerateur': parametres.nom_refrigerateur,
        'interval_minutes': parametres.interval_minutes,
        'profil': lire_profil(user),
        'min_temp': parametres.temperature_min,
        'max_temp': parametres.temperature_max,
        'incidents_ouverts': Incident.objects.filter(en_cours=True).count(),
        'incidents_clotures': Incident.objects.filter(en_cours=False).count(),
    }


def suivi_operateurs(incident, user):
    """Même rendu lors du chargement et lors des mises à jour automatiques."""
    if incident is None:
        return ''
    profil = lire_profil(user)
    if not profil and not user.is_superuser:
        return ''
    actifs = []
    for n, role in enumerate(('TECH', 'MANAGER', 'CEO'), start=1):
        if role_visible(incident, role):
            actifs.append({
                'role': role, 'recu': getattr(incident, f'ack{n}'),
                'date': getattr(incident, f'ack{n}_date'),
                'moi': bool(profil and profil.role == role),
            })
    return render_to_string('suivi_operateurs.html', {'incident': incident, 'actifs': actifs})


@login_required
@ensure_csrf_cookie
def dashboard(request):
    valeurs = contexte_commun(request.user)
    valeurs.update({
        'derniere': Dht11.objects.first(),
        'suivi_html': suivi_operateurs(Incident.objects.filter(en_cours=True).first(), request.user),
        'mesures_recentes': Dht11.objects.all()[:8],
        'incidents_recents': Incident.objects.all()[:5],
        'derniere_led': CommandeLed.objects.first(),
    })
    return render(request, 'dashboard.html', valeurs)


@login_required
def latest_json(request):
    mesure = Dht11.objects.first()
    if mesure is None:
        return JsonResponse({'detail': 'Aucune mesure disponible'}, status=404)
    return JsonResponse({'id': mesure.id, 'temp': mesure.temp, 'hum': mesure.hum,
                         'dt': mesure.dt.isoformat(), 'source': mesure.source})


@login_required
def status_json(request):
    depuis = timezone.now() - timedelta(hours=24)
    parametres = ParametresFroid.obtenir()
    mesures = list(Dht11.objects.filter(dt__gte=depuis).order_by('-dt')[:500].values('id', 'dt', 'temp', 'hum', 'source'))
    mesures.reverse()
    derniere = mesures[-1] if mesures else None
    if derniere is None:
        dernier_modele = Dht11.objects.first()
        if dernier_modele is not None:
            derniere = {'id': dernier_modele.pk, 'dt': dernier_modele.dt,
                        'temp': dernier_modele.temp, 'hum': dernier_modele.hum,
                        'source': dernier_modele.source}
    incident = Incident.objects.filter(en_cours=True).first()
    return JsonResponse({
        'stale': (bool(derniere) and (timezone.now() - derniere['dt']).total_seconds() > parametres.interval_minutes * 120),
        'latest': derniere,
        'suivi_html': suivi_operateurs(incident, request.user),
        'measurements': mesures,
        'incident': ({'id': incident.pk, 'min': incident.temperature_min,
                      'max': incident.temperature_max, 'count': incident.compteur_anomalies,
                      'debut': incident.debut} if incident else None),
        'open_count': Incident.objects.filter(en_cours=True).count(),
        'closed_count': Incident.objects.filter(en_cours=False).count(),
        'thresholds': {'min': parametres.temperature_min, 'max': parametres.temperature_max},
        'server_time': timezone.now(),
    })


@login_required
def incidents(request):
    profil = lire_profil(request.user)
    if profil is None and not request.user.is_superuser:
        return HttpResponseForbidden('Profil Operateur requis pour cette page.')
    contexte = contexte_commun(request.user)
    incidents_list = []
    for incident in Incident.objects.all()[:200]:
        role = profil.role if profil else ''
        n = {'TECH': 1, 'MANAGER': 2, 'CEO': 3}.get(role)
        peut_acquitter = bool(n and role_visible(incident, role) and not getattr(incident, f'ack{n}'))
        incidents_list.append({'incident': incident, 'peut_acquitter': peut_acquitter,
                               'role_visible': role_visible(incident, role)})
    contexte['elements'] = incidents_list
    return render(request, 'incidents.html', contexte)


@login_required
def incident_detail(request, pk):
    profil = lire_profil(request.user)
    if profil is None and not request.user.is_superuser:
        return HttpResponseForbidden('Profil Operateur requis.')
    incident = get_object_or_404(Incident, pk=pk)
    role = profil.role if profil else ''
    n = {'TECH': 1, 'MANAGER': 2, 'CEO': 3}.get(role)
    contexte = contexte_commun(request.user)
    contexte.update({'incident': incident, 'peut_acquitter': bool(n and role_visible(incident, role)
                      and not getattr(incident, f'ack{n}')),
                      'role_visible': role_visible(incident, role)})
    return render(request, 'incident_detail.html', contexte)


@login_required
@require_POST
def acquitter(request, pk):
    profil = lire_profil(request.user)
    if profil is None:
        return HttpResponseForbidden('Profil Operateur requis : aucun role attribue.')
    incident = get_object_or_404(Incident, pk=pk)
    if not role_visible(incident, profil.role):
        return HttpResponseForbidden('Niveau d escalation non atteint.')
    index = {'TECH': 1, 'MANAGER': 2, 'CEO': 3}[profil.role]
    champ_ack = f'ack{index}'
    # Vérification et écriture en une seule requête, même en cas de double clic.
    message = request.POST.get('message', '').strip()[:3000]
    modifie = Incident.objects.filter(pk=pk, **{champ_ack: False}).update(**{
        champ_ack: True, f'message{index}': message, f'ack{index}_date': timezone.now(),
    })
    if not modifie:
        return HttpResponseForbidden('Incident déjà acquitté par ce rôle. Commentaire conservé.')
    return redirect('incident_detail', pk=incident.pk)


@login_required
@require_POST
def cloturer_manuellement(request, pk):
    if not request.user.is_superuser:
        return HttpResponseForbidden('Seul un administrateur peut cloturer manuellement.')
    incident = get_object_or_404(Incident, pk=pk)
    incident.cloturer()
    return redirect('incident_detail', pk=pk)


def selection_archives(request):
    historique = Incident.objects.filter(en_cours=False).order_by('-debut', '-pk')
    debut, fin = (request.GET.get(c, '') for c in ('debut', 'fin'))
    try:
        mini = datetime.strptime(debut, '%Y-%m-%d').date() if debut else None
        maxi = datetime.strptime(fin, '%Y-%m-%d').date() if fin else None
    except ValueError:
        return historique.none(), '', '', 'Date invalide. Utilisez le format AAAA-MM-JJ.'
    if mini and maxi and mini > maxi:
        return historique.none(), debut, fin, 'La date de début doit précéder la date de fin.'
    if mini:
        historique = historique.filter(debut__date__gte=mini)
    if maxi:
        historique = historique.filter(debut__date__lte=maxi)
    return historique, debut, fin, ''


@login_required
def archive(request):
    historique, debut, fin, erreur = selection_archives(request)
    page = Paginator(historique, 25).get_page(request.GET.get('page'))
    contexte = contexte_commun(request.user)
    filtres = urlencode({'debut': debut, 'fin': fin})
    contexte.update({'incidents': page, 'filtre_debut': debut, 'filtre_fin': fin,
                     'filtres': filtres, 'erreur_filtre': erreur})
    return render(request, 'archive.html', contexte)


@login_required
def exporter_mesures_csv(request):
    reponse = HttpResponse(content_type='text/csv; charset=utf-8')
    reponse['Content-Disposition'] = 'attachment; filename="mesures_dht11.csv"'
    reponse.write('\ufeff')
    ecrivain = csv.writer(reponse)
    ecrivain.writerow(['id', 'date', 'temperature_C', 'humidite_pct', 'source'])
    for mesure in Dht11.objects.all().iterator():
        ecrivain.writerow([mesure.pk, mesure.dt.isoformat(), mesure.temp, mesure.hum, mesure.source])
    return reponse


def _texte_csv(valeur):
    # Éviter qu'un commentaire soit interprété comme formule dans un tableur.
    return "'" + valeur if valeur.lstrip().startswith(('=', '+', '-', '@')) else valeur


@login_required
def exporter_incidents_csv(request):
    selection = Incident.objects.all()
    if request.GET.get('archives') == '1':
        selection, _, _, erreur = selection_archives(request)
        if erreur:
            return HttpResponse(erreur, status=400)
    reponse = HttpResponse(content_type='text/csv; charset=utf-8')
    reponse['Content-Disposition'] = 'attachment; filename="incidents_coldchain.csv"'
    reponse.write('\ufeff')
    ecrivain = csv.writer(reponse)
    ecrivain.writerow(['id', 'debut', 'fin', 'etat', 'temperature_min', 'temperature_max',
                       'compteur_anomalies', 'duree_minutes', 'ack1', 'ack2', 'ack3', 'message1', 'message2', 'message3'])
    for incident in selection.iterator():
        ecrivain.writerow([incident.pk, incident.debut.isoformat(),
                           incident.fin.isoformat() if incident.fin else '',
                           'Cloture' if not incident.en_cours else 'En cours',
                           incident.temperature_min, incident.temperature_max,
                           incident.compteur_anomalies, incident.duree_minutes, incident.ack1, incident.ack2, incident.ack3,
                           *(_texte_csv(commentaire) for commentaire in
                             [incident.message1, incident.message2, incident.message3])])
    return reponse


@login_required
@require_POST
def commander_led(request):
    if lire_profil(request.user) is None and not request.user.is_superuser:
        return JsonResponse({'error': 'Profil operateur requis'}, status=403)
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'error': 'JSON invalide'}, status=400)
    etat = str(data.get('state', '')).upper()
    if etat not in ('ON', 'OFF'):
        return JsonResponse({'error': 'Etat attendu : ON ou OFF'}, status=400)
    commande = CommandeLed.objects.create(etat=etat, auteur=request.user, publiee=False)
    try:
        publier_commande_led(etat)
        commande.publiee = True
        commande.save(update_fields=['publiee'])
        return JsonResponse({'ok': True, 'state': etat, 'topic': f'devices/{settings.MQTT_DEVICE_ID}/cmd/led'})
    except Exception as exc:
        # Ne pas reveler de secrets issus de l exception dans l API.
        return JsonResponse({'error': 'Connexion MQTT impossible. Verifiez Mosquitto et son port 1883.'}, status=503)
