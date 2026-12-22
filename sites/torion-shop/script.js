(function () {
  'use strict';

  var form = document.getElementById('leadForm');
  var status = document.getElementById('formStatus');
  if (!form || !status) return;

  function setStatus(text, cls) {
    status.textContent = text;
    status.className = 'form-status ' + (cls || '');
  }

  function addTracking(payload) {
    var params = new URLSearchParams(window.location.search);
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(function (key) {
      payload[key] = params.get(key) || '';
    });
    payload.source = 'torion.shop';
    payload.channel = payload.channel || 'torion-shop';
    payload.path = window.location.pathname;
    payload.referrer = document.referrer || '';
    payload.created_at = new Date().toISOString();
  }

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    var data = new FormData(form);
    if (String(data.get('company') || '').trim()) return;

    var payload = {};
    data.forEach(function (value, key) { payload[key] = String(value || '').trim(); });
    addTracking(payload);

    var button = form.querySelector('button[type="submit"]');
    var oldText = button.textContent;
    button.disabled = true;
    button.textContent = 'Отправляем';
    setStatus('', '');

    fetch('/api/preorder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    }).then(function (response) {
      if (!response.ok) throw new Error('bad_status');
      return response.json().catch(function () { return { ok: true }; });
    }).then(function () {
      form.reset();
      setStatus('Готово. Сообщим о первом выпуске и условиях, когда они будут утверждены.', 'ok');
    }).catch(function () {
      setStatus('Не удалось отправить автоматически. Напишите на info@torion.su или попробуйте ещё раз позже.', 'err');
    }).finally(function () {
      button.disabled = false;
      button.textContent = oldText;
    });
  });
})();
