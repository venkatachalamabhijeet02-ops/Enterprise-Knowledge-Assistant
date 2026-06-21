import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import {
  clearStoredToken,
  fetchCurrentUser,
  getStoredToken,
  login as apiLogin,
  LoginRequest,
  register as apiRegister,
  RegisterRequest,
  setStoredToken,
  UserResponse,
} from "../api/auth";

/** User + loading flag — changes when session is restored or user logs in/out */
interface AuthState {
  user: UserResponse | null;
  isLoading: boolean;
}

/** Stable action functions — useCallback keeps references across re-renders */
interface AuthActions {
  login: (data: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => void;
}

interface AuthContextValue extends AuthState, AuthActions {}

const AuthStateContext = createContext<AuthState | null>(null);
const AuthActionsContext = createContext<AuthActions | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setIsLoading(false);
      return;
    }

    fetchCurrentUser()
      .then(setUser)
      .catch(() => {
        clearStoredToken();
        setUser(null);
      })
      .finally(() => setIsLoading(false));
  }, []);

  const login = useCallback(async (data: LoginRequest) => {
    const token = await apiLogin(data);
    setStoredToken(token.access_token);
    const me = await fetchCurrentUser();
    setUser(me);
  }, []);

  const register = useCallback(async (data: RegisterRequest) => {
    await apiRegister(data);
    await login({ email: data.email, password: data.password });
  }, [login]);

  const logout = useCallback(() => {
    clearStoredToken();
    setUser(null);
  }, []);

  const stateValue = useMemo(
    () => ({ user, isLoading }),
    [user, isLoading]
  );

  const actionsValue = useMemo(
    () => ({ login, register, logout }),
    [login, register, logout]
  );

  return (
    <AuthStateContext.Provider value={stateValue}>
      <AuthActionsContext.Provider value={actionsValue}>
        {children}
      </AuthActionsContext.Provider>
    </AuthStateContext.Provider>
  );
}

/** State only — re-renders when user or isLoading changes */
export function useAuthState(): AuthState {
  const ctx = useContext(AuthStateContext);
  if (!ctx) {
    throw new Error("useAuthState must be used within AuthProvider");
  }
  return ctx;
}

/** Actions only — stable functions; does not re-render when user/isLoading changes */
export function useAuthActions(): AuthActions {
  const ctx = useContext(AuthActionsContext);
  if (!ctx) {
    throw new Error("useAuthActions must be used within AuthProvider");
  }
  return ctx;
}

/** Combined hook (convenience) — re-renders on any auth state change */
export function useAuth(): AuthContextValue {
  return { ...useAuthState(), ...useAuthActions() };
}
