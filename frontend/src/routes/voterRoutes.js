import { API_URL } from "./authRoutes.js";
import { getCommitmentString } from "../commitment.js";

export async function getElections() {
  const res = await fetch(`${API_URL}/home`, {
    method: "GET",
    credentials: "include",
  });
  if (!res.ok) throw new Error("Error in getElections");
  return res.json();
}

export async function registerToElections(commitment) {
  const value = commitment || getCommitmentString();

  const res = await fetch(`${API_URL}/home`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ commitment: value }),
  });
  if (!res.ok) throw new Error("Error in registerToElections");
  return res.json();
}
