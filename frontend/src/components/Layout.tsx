import { Link, Outlet } from "react-router-dom";
import { useAuthActions, useAuthState } from "../context/AuthContext";

export default function Layout() {
  const { user } = useAuthState();
  const { logout } = useAuthActions();

  return (
    <div className="app-layout">
      <header className="app-header">
        <strong>Enterprise Knowledge Assistant</strong>
        <nav>
          <Link to="/">Home</Link>
          {user ? (
            <>
              <Link to="/dashboard">Dashboard</Link>
              <Link to="/chat">Chat</Link>
              <span className="nav-user">{user.email}</span>
              <button type="button" className="nav-logout" onClick={logout}>
                Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/login">Login</Link>
              <Link to="/register">Register</Link>
            </>
          )}
        </nav>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
