// src/components/Login.jsx
import { useSearchParams } from "react-router-dom";
import { loginWithCie } from "../routes/authRoutes.js";

export default function Login() {
  const [params] = useSearchParams();
  const error = params.get("error");

  return (
    <div className="container text-center mt-5">
      <h1>Accedi a FairVote</h1>
      {error && (
        <div className="alert alert-danger" role="alert">Accesso non riuscito ({error}).</div>
      )}
      <button className="btn btn-primary" onClick={loginWithCie}>
        Accedi con CIE
      </button>
    </div>
  );
}