/* Affichage pur JavaScript, sans bibliotheque externe ni donnees inventees. */
'use strict';
const element = (id) => document.getElementById(id);
const urlStatus = '/api/status/';
const urlLed = '/api/led/';
const number = (value) => Number(value).toFixed(1);
const formatDate = (value) => value ? new Date(value).toLocaleString('fr-FR', {dateStyle: 'short', timeStyle: 'short'}) : '—';

function afficherEtat(latest, seuils, incident, stale) {
  const device = element('device-state');
  const badge = element('temperature-badge');
  const summary = element('incident-summary');
  if (!latest) {
    element('current-temp').textContent = '--';
    element('current-hum').textContent = '--';
    summary.textContent = 'Aucune anomalie';
    summary.className = 'pill success';
    element('active-incident-notice').textContent = 'Aucun incident actif.';
    element('latest-time').textContent = '—';
    element('latest-source').textContent = '—';
    badge.textContent = 'En attente';
    badge.className = 'pill neutral';
    device.className = 'device-state offline';
    device.querySelector('strong').textContent = 'Aucune mesure';
    device.querySelector('small').textContent = 'Exécutez demo_measurements ou le subscriber MQTT';
    return;
  }
  element('current-temp').textContent = number(latest.temp);
  element('current-hum').textContent = number(latest.hum);
  element('latest-time').textContent = formatDate(latest.dt);
  element('latest-source').textContent = latest.source;
  const anomalie = Number(latest.temp) < seuils.min || Number(latest.temp) > seuils.max;
  badge.textContent = anomalie ? 'Hors plage' : 'Normale';
  badge.className = 'pill ' + (anomalie ? 'danger' : 'success');
  device.className = 'device-state ' + (stale ? 'offline' : anomalie ? 'warning' : '');
  device.querySelector('strong').textContent = stale ? 'Données anciennes' : anomalie ? 'Anomalie détectée' : 'Température conforme';
  device.querySelector('small').textContent = stale ? 'Vérifiez le capteur et la connexion MQTT' : anomalie ? 'Incident enregistré automatiquement' : 'Dans la plage acceptable';
  summary.className = 'pill ' + (incident ? 'danger' : 'success');
  summary.textContent = incident ? 'Action nécessaire' : 'Aucune anomalie';
  element('active-incident-notice').textContent = incident
    ? `Incident #${incident.id} : ${incident.count} mesure(s) anormale(s), min ${number(incident.min)} °C, max ${number(incident.max)} °C.`
    : 'Aucun incident actif.';
}

function ajouterCellule(ligne, valeur) {
  const cellule = document.createElement('td');
  cellule.textContent = valeur;
  ligne.appendChild(cellule);
  return cellule;
}

function afficherMesures(mesures, seuils) {
  const corps = element('measurements-body');
  corps.replaceChildren();
  if (!mesures.length) {
    const ligne = document.createElement('tr');
    const cellule = ajouterCellule(ligne, 'Aucune mesure dans les dernières 24 heures.');
    cellule.colSpan = 5;
    corps.appendChild(ligne);
    return;
  }
  [...mesures].reverse().slice(0, 8).forEach((mesure) => {
    const ligne = document.createElement('tr');
    const anomalie = mesure.temp < seuils.min || mesure.temp > seuils.max;
    ajouterCellule(ligne, formatDate(mesure.dt));
    ajouterCellule(ligne, `${number(mesure.temp)} °C`);
    ajouterCellule(ligne, `${number(mesure.hum)} %`);
    ajouterCellule(ligne, mesure.source);
    const celluleEtat = document.createElement('td');
    const badge = document.createElement('span');
    badge.className = 'pill ' + (anomalie ? 'danger' : 'success');
    badge.textContent = anomalie ? 'Anomalie' : 'Normal';
    celluleEtat.appendChild(badge);
    ligne.appendChild(celluleEtat);
    corps.appendChild(ligne);
  });
}

function dessinerGraphe(mesures, seuils) {
  const canvas = element('temp-chart');
  const width = canvas.parentElement.clientWidth || 600;
  const height = canvas.parentElement.clientHeight || 275;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const ctx = canvas.getContext('2d');
  ctx.scale(ratio, ratio);
  ctx.clearRect(0, 0, width, height);
  const padding = {left: 43, right: 16, top: 14, bottom: 34};
  const chartW = Math.max(1, width - padding.left - padding.right);
  const chartH = Math.max(1, height - padding.top - padding.bottom);
  if (!mesures.length) {
    ctx.fillStyle = '#9aa8b9';
    ctx.font = '13px Segoe UI, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Aucune mesure : lancez la simulation pour remplir le graphique.', width / 2, height / 2);
    element('chart-count').textContent = '0 mesure';
    return;
  }
  const valeurs = mesures.map((point) => Number(point.temp));
  const min = Math.floor(Math.min(...valeurs, seuils.min) - 2);
  const max = Math.ceil(Math.max(...valeurs, seuils.max) + 2);
  const interval = Math.max(1, max - min);
  const y = (value) => padding.top + ((max - value) / interval) * chartH;
  const x = (index) => padding.left + (mesures.length === 1 ? chartW / 2 : index * chartW / (mesures.length - 1));
  ctx.font = '11px Segoe UI, sans-serif';
  ctx.textAlign = 'right';
  for (let k = 0; k <= 4; k++) {
    const value = min + k * interval / 4;
    const yPos = y(value);
    ctx.strokeStyle = '#edf1f6';
    ctx.setLineDash([]);
    ctx.beginPath(); ctx.moveTo(padding.left, yPos); ctx.lineTo(width - padding.right, yPos); ctx.stroke();
    ctx.fillStyle = '#9ba9ba';
    ctx.fillText(value.toFixed(0) + '°', padding.left - 9, yPos + 4);
  }
  [seuils.min, seuils.max].forEach((seuil) => {
    ctx.strokeStyle = '#e2a045';
    ctx.setLineDash([5, 5]);
    ctx.beginPath();ctx.moveTo(padding.left, y(seuil));ctx.lineTo(width - padding.right, y(seuil));ctx.stroke();
  });
  ctx.setLineDash([]);
  ctx.beginPath();
  mesures.forEach((point, index) => index === 0 ? ctx.moveTo(x(index), y(point.temp)) : ctx.lineTo(x(index), y(point.temp)));
  ctx.lineTo(x(mesures.length - 1), padding.top + chartH);
  ctx.lineTo(x(0), padding.top + chartH);
  ctx.closePath();
  ctx.fillStyle = 'rgba(57,123,243,.09)';
  ctx.fill();
  ctx.beginPath();
  mesures.forEach((point, index) => index === 0 ? ctx.moveTo(x(index), y(point.temp)) : ctx.lineTo(x(index), y(point.temp)));
  ctx.strokeStyle = '#397bf3';
  ctx.lineWidth = 2.6;
  ctx.stroke();
  mesures.forEach((point, index) => {
    if (mesures.length > 65 && index % 3 !== 0 && index !== mesures.length - 1) return;
    ctx.beginPath();ctx.arc(x(index), y(point.temp), 3.2, 0, 2 * Math.PI);
    ctx.fillStyle = point.temp < seuils.min || point.temp > seuils.max ? '#df5967' : '#397bf3';
    ctx.fill();
  });
  const labels = [0, Math.floor((mesures.length - 1) / 2), mesures.length - 1];
  ctx.fillStyle = '#91a1b4';
  ctx.textAlign = 'center';
  [...new Set(labels)].forEach((index) => {
    const time = new Date(mesures[index].dt).toLocaleTimeString('fr-FR', {hour: '2-digit', minute: '2-digit'});
    ctx.fillText(time, x(index), height - 10);
  });
  element('chart-count').textContent = `${mesures.length} mesure(s)`;
}

let latestDataset = null;
async function rafraichir() {
  try {
    const response = await fetch(urlStatus, {headers: {'Accept': 'application/json'}, credentials: 'same-origin'});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const data = await response.json();
    latestDataset = data;
    // Fragment Django auto-échappé. Ne pas remplacer les liens en cours de navigation.
    const zone = element('escalade');
    const fragment = data.suivi_html || '';
    if (zone.dataset.rendu !== fragment) {
      const focus = zone.contains(document.activeElement) ? document.activeElement.getAttribute('href') : null;
      zone.innerHTML = fragment;
      zone.dataset.rendu = fragment;
      if (focus) {
        const lien = Array.from(zone.querySelectorAll('a')).find(a => a.getAttribute('href') === focus);
        if (lien) lien.focus({preventScroll: true});
      }
    }
    afficherEtat(data.latest, data.thresholds, data.incident, data.stale);
    afficherMesures(data.measurements, data.thresholds);
    dessinerGraphe(data.measurements, data.thresholds);
    element('open-count').textContent = data.open_count;
    element('closed-count').textContent = data.closed_count;
    element('last-refresh').textContent = 'Actualisé à ' + new Date().toLocaleTimeString('fr-FR');
  } catch (erreur) {
    element('last-refresh').textContent = 'Connexion Django perdue : ' + erreur.message;
  }
}

function lireCookie(nom) {
  const cookies = document.cookie.split(';').map((entry) => entry.trim());
  const match = cookies.find((entry) => entry.startsWith(nom + '='));
  return match ? decodeURIComponent(match.substring(nom.length + 1)) : '';
}
async function envoyerCommandeLED(etat) {
  const feedback = element('led-feedback');
  feedback.className = 'small-help';
  feedback.textContent = 'Envoi en cours via MQTT...';
  try {
    const response = await fetch(urlLed, {method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': lireCookie('csrftoken')},
      body: JSON.stringify({state: etat})});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Erreur HTTP');
    element('led-bulb').classList.toggle('on', etat === 'ON');
    element('led-label').textContent = 'Commande publiée : ' + etat;
    feedback.className = 'small-help ok';
    feedback.textContent = `Commande ${etat} publiée sur ${data.topic}. Vérifiez la LED réelle.`;
  } catch (erreur) {
    feedback.className = 'small-help error';
    feedback.textContent = erreur.message;
  }
}

window.addEventListener('resize', () => { if (latestDataset) dessinerGraphe(latestDataset.measurements, latestDataset.thresholds); });
document.addEventListener('DOMContentLoaded', () => {
  element('refresh-button').addEventListener('click', rafraichir);
  document.querySelectorAll('[data-led]').forEach((bouton) => bouton.addEventListener('click', () => envoyerCommandeLED(bouton.dataset.led)));
  rafraichir();
  setInterval(rafraichir, 15000);
});
