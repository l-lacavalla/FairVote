import { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";

import Navbar from "./components/Navbar.jsx";
import Home from "./components/Home.jsx";
import Login from "./components/Login.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import { getMe } from "./routes/authRoutes.js";

export default function App() {
  const [authenticated, setAuthenticated] = useState(null);   // null = sto controllando

  useEffect(() => {
    getMe()
      .then((r) => setAuthenticated(r.authenticated))
      .catch(() => setAuthenticated(false));
  }, []);

  return (
    <>
      <Navbar authenticated={authenticated} setAuthenticated={setAuthenticated} />
      <main className="container py-4">
        <Routes>
          <Route path="/" element={<Navigate to="/elections" replace />} />
          <Route path="/login" element={<Login />} />
          <Route
            path="/elections"
            element={
              <ProtectedRoute authenticated={authenticated}>
                <Home />
              </ProtectedRoute>
            }
          />
        </Routes>
      </main>
    </>
  );
}