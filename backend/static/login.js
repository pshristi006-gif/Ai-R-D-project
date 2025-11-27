const form = document.getElementById('loginForm');
const errorMsg = document.getElementById('errorMsg');

form.addEventListener('submit', async (e) => {
  e.preventDefault();

  const email = document.getElementById('email').value;
  const password = document.getElementById('password').value;

  errorMsg.style.display = "none";

  try {
    const response = await fetch('/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ email, password })
    });

    const data = await response.json();

    if (response.ok) {
      window.location.href = "/dashboard";
    } else {
      errorMsg.textContent = data.message || "Login failed";
      errorMsg.style.display = "block";
    }
  } catch (err) {
    errorMsg.textContent = "Server not reachable";
    errorMsg.style.display = "block";
  }
});
