'use strict';
if (document.body.classList.contains('readonly-demo')) {
  const status = document.querySelector('.local');
  status.textContent = 'Read-only demo · sample data only';
}
