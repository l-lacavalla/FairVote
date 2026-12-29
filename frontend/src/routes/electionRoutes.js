import { API_URL } from "./authRoutes.js";

export async function createElection({
  type,
  name,
  description,
  voting_start,
  voting_end,
  candidates = [],
  census_file, // oggetto File preso da <input type="file">
}) {
  const formData = new FormData();
  formData.append("type", type);
  if (name) formData.append("name", name);
  formData.append("description", description);
  formData.append("voting_start", new Date(voting_start).toISOString());
  formData.append("voting_end", new Date(voting_end).toISOString());
  formData.append("candidates", JSON.stringify(candidates));
  formData.append("census_file", census_file);

  // Niente Content-Type: lo imposta il browser, con il boundary corretto
  const res = await fetch(`${API_URL}/election/create`, {
    method: "POST",
    credentials: "include",
    body: formData,
  });
  if (!res.ok) throw new Error("Error in createElection");
  return res.json();
}

export async function getElection(id) {
  const res = await fetch(`${API_URL}/election/${encodeURIComponent(id)}`, {
    method: "GET",
    credentials: "include",
  });
  if (!res.ok) throw new Error("Error in getElection");
  return res.json();
}