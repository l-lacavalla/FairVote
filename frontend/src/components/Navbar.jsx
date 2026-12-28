import { Link, useNavigate } from "react-router-dom";
import { logoutFetch } from "../routes/authRoutes.js";

export default function Navbar({ authenticated, setAuthenticated }) {
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logoutFetch();
    setAuthenticated(false);
    navigate("/login");
  };

  return (
    <nav className="container py-2">
      <div className="row">
        <div className="col-auto"><Link to="/">FairVote</Link></div>
        {authenticated ? (
          <>
            <div className="col-auto"><Link to="/elections">Elezioni</Link></div>
            <button className="col-auto" onClick={handleLogout}>Logout</button>
          </>
        ) : (
          <div className="col-auto"><Link to="/login">Accedi</Link></div>
        )}
      </div>
    </nav>
  );
}