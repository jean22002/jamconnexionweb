import { createContext, useContext, useState, useEffect } from "react";
import axios from "axios";
import { toast } from "sonner";

const AuthContext = createContext(null);

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem("token"));

  useEffect(() => {
    const initAuth = async () => {
      try {
        const savedToken = localStorage.getItem("token");
        if (savedToken) {
          // Try to get user with saved token
          const response = await axios.get(`${API}/auth/me`, {
            headers: { Authorization: `Bearer ${savedToken}` }
          });
          setUser(response.data);
          setToken(savedToken);
        }
      } catch (error) {
        // Token invalid, clear it
        localStorage.removeItem("token");
        setToken(null);
        setUser(null);
      }
      setLoading(false);
    };

    initAuth();
  }, []);

  // Build 320u — connexion à un autre compte dans un autre onglet : cet onglet suit le nouveau compte
  useEffect(() => {
    const onStorage = (e) => {
      if (e.key !== "token" || e.newValue === e.oldValue) return;
      if (e.newValue) sessionStorage.setItem("account_switched", "1");
      if (!e.newValue) window.location.assign("/auth");
      else if (window.location.pathname.startsWith("/auth")) window.location.assign("/musician");
      else window.location.reload();
    };
    window.addEventListener("storage", onStorage);
    if (sessionStorage.getItem("account_switched")) {
      sessionStorage.removeItem("account_switched");
      setTimeout(() => toast.info("Vous vous êtes connecté avec un autre compte dans un autre onglet : cet onglet a été mis à jour.", { id: "account-switched", duration: 8000 }), 800);
    }
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  // Build 320s — session expirée : on vérifie une fois puis on renvoie vers la connexion (au lieu d'écrans vides)
  useEffect(() => {
    let checking = false;
    const id = axios.interceptors.response.use(undefined, async (error) => {
      const cfg = error.config || {};
      const auth = cfg.headers?.Authorization || cfg.headers?.authorization;
      if (error.response?.status === 401 && auth && !cfg._sessionCheck && !checking && !/\/auth\/(login|logout)/.test(cfg.url || "")) {
        checking = true;
        try {
          await axios.get(`${API}/auth/me`, { headers: { Authorization: auth }, _sessionCheck: true });
        } catch (e) {
          if (e.response?.status === 401 && localStorage.getItem("token")) {
            localStorage.removeItem("token");
            setToken(null);
            setUser(null);
            if (!window.location.pathname.startsWith("/auth")) window.location.assign("/auth?session=expired");
          }
        } finally {
          checking = false;
        }
      }
      return Promise.reject(error);
    });
    return () => axios.interceptors.response.eject(id);
  }, []);

  const login = async (email, password) => {
    const response = await axios.post(
      `${API}/auth/login`, 
      { email, password }
    );
    const { token, user: userData } = response.data;
    
    // Store token in localStorage for cross-domain compatibility
    localStorage.setItem("token", token);
    setToken(token);
    setUser(userData);
    return userData;
  };

  const register = async (email, password, name, role, extra = {}) => {
    const response = await axios.post(
      `${API}/auth/register`, 
      { email, password, name, role, ...extra }
    );
    // Build 263 — pas de connexion avant confirmation de l'email
    return { ...response.data.user, pendingVerification: true };
  };

  const logout = async () => {
    try {
      // Call logout endpoint (clears cookie if any)
      await axios.post(`${API}/auth/logout`, {}, {
        headers: token ? { Authorization: `Bearer ${token}` } : {}
      });
    } catch (error) {
      // Silently fail
    } finally {
      localStorage.removeItem("token");
      setToken(null);
      setUser(null);
    }
  };

  const refreshUser = async () => {
    try {
      const savedToken = localStorage.getItem("token");
      if (savedToken) {
        const response = await axios.get(`${API}/auth/me`, {
          headers: { Authorization: `Bearer ${savedToken}` }
        });
        setUser(response.data);
      } else {
        setUser(null);
      }
    } catch (error) {
      localStorage.removeItem("token");
      setToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ 
      user, 
      token,
      loading, 
      login, 
      register, 
      logout, 
      refreshUser 
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};
