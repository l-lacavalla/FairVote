import {API_URL} from "./authRoutes.js";
import { getCommitment } from "../commitment.js";

//Chiedere da cosa è composto commitment e come generare Nullifier e Secret
export async function getElections() {
  const res = await fetch(`${API_URL}/home`, {
    method: "GET",
    credentials: "include",
  });
  if (!res.ok) throw new Error("Error in getElections");
  return res.json();
}

export async function registerToElections(commitment) {
  commitment = getCommitment();

  const res = await fetch(`${API_URL}/home`, {
    method: "POST",
    credentials: "include",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({commitment})
  });
  if (!res.ok) throw new Error("Error in registerToElections");
  return res.json();
}