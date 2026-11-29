'use strict';
let challenge = null;
const form = document.getElementById('login-form');
const button = document.getElementById('sign-in');
const message = document.getElementById('login-message');
if (window.location.hash === '#password-changed') {
  message.textContent = 'Password changed. Sign in with your new password.';
  message.className = 'success';
  window.history.replaceState(null, '', '/login');
}
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (button.disabled) return;
  button.disabled = true; message.textContent = 'Signing in…'; message.className = '';
  try {
    const response = await fetch(challenge ? '/api/login/verify' : '/api/login', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(challenge ? {challenge, code:document.getElementById('login-code').value} : Object.fromEntries(new FormData(form).entries()))});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Sign in failed.');
    form.elements.password.value = '';
    if (data.two_factor_required) {
      challenge = data.challenge;
      form.elements.password.required = false;
      form.elements.password.disabled = true;
      form.elements.username.disabled = true;
      document.getElementById('login-code-row').hidden = false;
      document.getElementById('login-code').required = true;
      document.getElementById('login-restart').hidden = false;
      button.textContent = 'Подтвердить код'; button.disabled = false;
      message.textContent = 'Код отправлен в Telegram. Действует 5 минут. Новый код можно запросить через минуту.';
      document.getElementById('login-code').focus();
      return;
    }
    window.location.replace('/');
  } catch (error) {
    message.textContent = error instanceof TypeError ? 'Cannot connect. Start the server and try again.' : error.message;
    message.className = 'error'; button.disabled = false;
  }
});
document.getElementById('open-register').addEventListener('click', () => { window.location.href = '/register'; });

document.getElementById('login-restart').addEventListener('click', () => window.location.reload());
