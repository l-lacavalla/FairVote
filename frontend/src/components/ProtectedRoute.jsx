import { Navigate } from "react-router-dom";

export default function ProtectedRoute({ authenticated, children }) {
  if (authenticated === null) return <p>Caricamento...</p>;   // sto ancora chiedendo /auth/me
  if (!authenticated) return <Navigate to="/login" replace />;
  return children;
}