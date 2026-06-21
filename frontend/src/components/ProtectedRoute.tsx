import { Navigate, useLocation } from "react-router-dom";
import { useAuthState } from "../context/AuthContext";

/**
 * Route guard — redirects to /login if user is not authenticated.
 * Angular analog: AuthGuard on a route.
 */
export default function ProtectedRoute({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, isLoading } = useAuthState();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="card">
        <p>Checking authentication…</p>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  return <>{children}</>;
}
