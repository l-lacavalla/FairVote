export const API_URL = "http://localhost:8000";

export function loginWithCie() {
  window.location.href = `${API_URL}/auth/login`;
}

export async function getMe() {
  const res = await fetch(`${API_URL}/auth/me`, { credentials: "include" });
  return res.ok ? res.json() : { authenticated: false };
}

export async function logoutFetch() {
  return fetch(`${API_URL}/auth/logout`, { method: "POST", credentials: "include" });
}