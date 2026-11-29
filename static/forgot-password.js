'use strict';
const requestForm = document.getElementById('request-form');
const resetForm = document.getElementById('reset-form');
const message = document.getElementById('message');
const countdownDisplay = document.getElementById('recovery-countdown');
const requestButton = document.getElementById('request-code');
const resetButton = document.getElementById('reset-password');
let challenge = '';
let countdown;
let deadline;

function clearChallenge() {
  clearInterval(countdown);
  challenge = '';
  resetForm.reset();
  resetForm.hidden = true;
}

function updateCountdown() {
  const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
  const minutes = Math.floor(seconds / 60);
  countdownDisplay.textContent = minutes + ':' + String(seconds % 60).padStart(2, '0');
  countdownDisplay.dateTime = 'PT' + seconds + 'S';
  if (seconds === 0) {
    clearChallenge();
    message.textContent = 'The recovery code expired. Request a new code.';
  }
}

async function post(path, body) {
  const response = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed.');
  return data;
}

requestForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (requestButton.disabled) return;
  requestButton.disabled = true;
  try {
    const data = await post('/api/password/request', Object.fromEntries(new FormData(requestForm)));
    clearChallenge();
    challenge = data.challenge;
    deadline = performance.now() + data.expires_in * 1000;
    resetForm.hidden = false;
    countdown = setInterval(updateCountdown, 250);
    updateCountdown();
    message.textContent = data.message;
    document.getElementById('code').focus();
  } catch (error) {
    message.textContent = error instanceof TypeError ? 'Cannot connect to the server.' : error.message;
  } finally {
    requestButton.disabled = false;
  }
});

resetForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (resetButton.disabled || requestButton.disabled || !challenge) return;
  updateCountdown();
  if (!challenge) return;
  resetButton.disabled = requestButton.disabled = true;
  try {
    await post('/api/password/reset', {...Object.fromEntries(new FormData(resetForm)), challenge});
    clearChallenge();
    requestForm.hidden = true;
    message.textContent = 'Password changed. Go back to sign in and use your new password.';
  } catch (error) {
    if (challenge) message.textContent = error instanceof TypeError ? 'Cannot connect to the server.' : error.message;
  } finally {
    resetButton.disabled = requestButton.disabled = false;
  }
});
