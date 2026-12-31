import { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";

import Navbar from "./components/Navbar.jsx";
import Home from "./components/Home.jsx";
import Login from "./components/Login.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import { getMe } from "./routes/authRoutes.js";
import Module from "./components/Module.jsx";
import VotePage from "./components/VotePage.jsx";
import ResultsPage from "./components/ResultsPage.jsx";


export default function App() {
  const [authenticated, setAuthenticated] = useState(null); // null = sto controllando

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
          <Route path="/" element={<Navigate to="/home" replace />} />
          <Route path="/login" element={<Login />} />
          <Route
            path="/home"
            element={
              <ProtectedRoute authenticated={authenticated}>
                <Home />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/home" replace />} />
          <Route path="/election/create" element={
            <ProtectedRoute authenticated={authenticated}>
              <Module />
              </ProtectedRoute>
            }
          />
          <Route path="/election/:id/vote" element={
            <ProtectedRoute authenticated={authenticated}>
              <VotePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/election/:id/results"
            element={
              <ProtectedRoute authenticated={authenticated}>
                <ResultsPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/home" replace />} />
        </Routes>
      </main>
    </>
  );
}