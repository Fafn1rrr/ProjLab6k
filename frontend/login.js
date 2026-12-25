const loginForm = document.getElementById('loginForm');
const loginError = document.getElementById('loginError');
const loginButton = document.getElementById('loginButton');

loginForm.onsubmit = async function (event) {
  event.preventDefault();
  loginError.textContent = '';

  const username = loginForm.elements.username.value.trim();
  const password = loginForm.elements.password.value;
  if (!username || !password) {
    loginError.textContent = 'Enter the username and password.';
    return;
  }

  loginButton.disabled = true;
  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    const result = await response.json().catch(() => null);
    if (!response.ok) {
      loginError.textContent = (result && result.message) || 'Server error (' + response.status + ').';
      return;
    }
    window.location.href = '/';
  } catch (error) {
    loginError.textContent = 'Could not connect to the server.';
  } finally {
    loginButton.disabled = false;
  }
};
