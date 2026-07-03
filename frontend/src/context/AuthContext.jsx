import { createContext, useCallback, useContext, useEffect, useState } from "react";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const AuthCtx = createContext({
  token: null,
  lead: null,
  login: async () => {},
  submitLead: async () => {},
  logout: () => {},
  ready: false,
});

const LS_TOKEN = "dc_token";
const LS_LEAD = "dc_lead_email";

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(LS_TOKEN));
  const [lead, setLead] = useState(() => localStorage.getItem(LS_LEAD));
  const [ready, setReady] = useState(false);

  // Bootstrap: validate existing token, otherwise pull a guest token so every
  // API call has a valid Bearer header even though the app is publicly open.
  useEffect(() => {
    let cancelled = false;
    async function bootstrap() {
      const stored = localStorage.getItem(LS_TOKEN);
      if (stored) {
        try {
          await axios.get(`${API}/auth/verify`, {
            headers: { Authorization: `Bearer ${stored}` },
          });
          if (!cancelled) {
            setToken(stored);
            setReady(true);
          }
          return;
        } catch {
          localStorage.removeItem(LS_TOKEN);
        }
      }
      try {
        const res = await axios.post(`${API}/auth/guest`);
        const t = res.data.token;
        localStorage.setItem(LS_TOKEN, t);
        if (!cancelled) setToken(t);
      } catch {
        // backend offline or open_access disabled — UI will still render
      } finally {
        if (!cancelled) setReady(true);
      }
    }
    bootstrap();
    return () => { cancelled = true; };
  }, []);

  const login = useCallback(async (password) => {
    const res = await axios.post(`${API}/auth/login`, { password });
    const t = res.data.token;
    localStorage.setItem(LS_TOKEN, t);
    setToken(t);
    return t;
  }, []);

  const submitLead = useCallback(async (email) => {
    const res = await axios.post(`${API}/leads`, { email, source: "landing" });
    const t = res.data.token;
    localStorage.setItem(LS_TOKEN, t);
    localStorage.setItem(LS_LEAD, email);
    setToken(t);
    setLead(email);
    return t;
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(LS_TOKEN);
    localStorage.removeItem(LS_LEAD);
    setToken(null);
    setLead(null);
  }, []);

  return (
    <AuthCtx.Provider value={{ token, lead, login, submitLead, logout, ready }}>
      {children}
    </AuthCtx.Provider>
  );
}

export const useAuth = () => useContext(AuthCtx);

export function authHeaders() {
  const t = localStorage.getItem(LS_TOKEN);
  return t ? { Authorization: `Bearer ${t}` } : {};
}
