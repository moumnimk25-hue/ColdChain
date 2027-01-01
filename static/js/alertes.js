'use strict';

document.querySelectorAll('.essai').forEach(form => {
  form.addEventListener('submit', event => {
    const bouton = form.querySelector('button');
    if (bouton.getAttribute('aria-busy') === 'true') {
      event.preventDefault();
      return;
    }
    bouton.textContent = 'Envoi en cours…';
    bouton.setAttribute('aria-busy', 'true');
  });
});

// Une page rétablie depuis l’historique doit rester utilisable.
window.addEventListener('pageshow', () => {
  document.querySelectorAll('.essai button[aria-busy="true"]').forEach(bouton => {
    bouton.removeAttribute('aria-busy');
    bouton.textContent = bouton.value === 'gmail' ? 'Tester Gmail' : 'Tester Telegram';
  });
});
