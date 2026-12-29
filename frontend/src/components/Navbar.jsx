import { useNavigate } from "react-router-dom";
import { logoutFetch } from "../routes/authRoutes.js";

export default function Navbar({ authenticated, setAuthenticated }) {
  const navigate = useNavigate();

  const handleLogout = async () => {
    try {
      await logoutFetch();
    } catch (err) {
      console.error("Errore durante il logout:", err);
    } finally {
      setAuthenticated(false);
      navigate("/login");
    }
  };

  return (
    <nav className="container py-2 border-bottom mb-3">
      <div className="d-flex justify-content-between align-items-center">
        <div className="fw-bold">FairVote</div>
        {authenticated && (
          <button
            type="button"
            className="btn btn-outline-secondary btn-sm"
            onClick={handleLogout}
          >
            Logout
          </button>
        )}
      </div>
    </nav>
  );
}
