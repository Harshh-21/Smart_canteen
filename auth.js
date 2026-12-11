const authApi = async (path, body) => {
  const response = await fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body)
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    const message = Array.isArray(detail)
      ? detail.map(issue => issue.msg).join(" ")
      : detail || "Something went wrong. Please try again.";
    throw new Error(message);
  }
  return data;
};

document.querySelectorAll(".password-toggle").forEach(button => {
  button.addEventListener("click", () => {
    const input = button.parentElement.querySelector("input");
    const showing = input.type === "password";
    input.type = showing ? "text" : "password";
    button.textContent = showing ? "Hide" : "Show";
    button.setAttribute("aria-label", `${showing ? "Hide" : "Show"} password`);
    button.setAttribute("aria-pressed", String(showing));
  });
});

const loginForm = document.getElementById("loginForm");
if (loginForm) {
  const error = document.getElementById("loginError");
  document.getElementById("forgotLink").addEventListener("click", event => {
    event.preventDefault();
    document.getElementById("forgotNotice").hidden = false;
  });
  if (new URLSearchParams(location.search).get("registered") === "1") {
    document.getElementById("registeredMessage").hidden = false;
  }
  loginForm.addEventListener("submit", async event => {
    event.preventDefault();
    error.hidden = true;
    const form = new FormData(loginForm);
    const button = loginForm.querySelector(".submit-button");
    button.disabled = true;
    try {
      await authApi("/api/v1/auth/login", {
        identifier: form.get("identifier"),
        password: form.get("password"),
        remember_me: form.has("remember_me")
      });
      location.assign("/");
    } catch (reason) {
      error.textContent = reason.message;
      error.hidden = false;
      button.disabled = false;
    }
  });
}

const registerForm = document.getElementById("registerForm");
if (registerForm) {
  const error = document.getElementById("registerError");
  const success = document.getElementById("registerSuccess");
  registerForm.addEventListener("submit", async event => {
    event.preventDefault();
    error.hidden = true;
    success.hidden = true;
    if (!registerForm.reportValidity()) return;
    const form = new FormData(registerForm);
    if (form.get("password") !== form.get("confirm_password")) {
      error.textContent = "Passwords do not match.";
      error.hidden = false;
      return;
    }
    const button = registerForm.querySelector(".submit-button");
    button.disabled = true;
    try {
      await authApi("/api/v1/auth/register", {
        full_name: form.get("full_name"),
        email: form.get("email"),
        username: form.get("username"),
        password: form.get("password"),
        confirm_password: form.get("confirm_password")
      });
      success.textContent = "Account created. Taking you to sign in…";
      success.hidden = false;
      registerForm.reset();
      window.setTimeout(() => location.assign("/login?registered=1"), 700);
    } catch (reason) {
      error.textContent = reason.message;
      error.hidden = false;
      button.disabled = false;
    }
  });
}
