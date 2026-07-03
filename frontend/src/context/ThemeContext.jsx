import { createContext, useContext, useEffect, useState, useCallback } from "react";

const ThemeContext = createContext({
  theme: "system",         // user preference: 'system' | 'light' | 'dark'
  resolved: "dark",        // actually applied: 'light' | 'dark'
  setTheme: () => {},
  toggle: () => {},
});

const STORAGE_KEY = "dc_theme";

function getSystemTheme() {
  if (typeof window === "undefined" || !window.matchMedia) return "dark";
  return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

function applyTheme(resolved) {
  if (typeof document === "undefined") return;
  const html = document.documentElement;
  html.classList.toggle("light", resolved === "light");
  html.classList.toggle("dark", resolved === "dark");
  html.setAttribute("data-theme", resolved);
}

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => {
    if (typeof window === "undefined") return "system";
    return localStorage.getItem(STORAGE_KEY) || "system";
  });
  const [resolved, setResolved] = useState(() => {
    if (typeof window === "undefined") return "dark";
    const t = localStorage.getItem(STORAGE_KEY) || "system";
    return t === "system" ? getSystemTheme() : t;
  });

  // Apply resolved theme on mount and when it changes
  useEffect(() => {
    applyTheme(resolved);
  }, [resolved]);

  // Recompute resolved when preference changes
  useEffect(() => {
    const r = theme === "system" ? getSystemTheme() : theme;
    setResolved(r);
  }, [theme]);

  // Listen to system changes only when in 'system' mode
  useEffect(() => {
    if (theme !== "system" || typeof window === "undefined" || !window.matchMedia) return;
    const mql = window.matchMedia("(prefers-color-scheme: light)");
    const handler = (e) => setResolved(e.matches ? "light" : "dark");
    mql.addEventListener?.("change", handler);
    return () => mql.removeEventListener?.("change", handler);
  }, [theme]);

  const setTheme = useCallback((value) => {
    setThemeState(value);
    if (typeof window !== "undefined") {
      localStorage.setItem(STORAGE_KEY, value);
    }
  }, []);

  const toggle = useCallback(() => {
    // Cycle: system → light → dark → system
    const order = ["system", "light", "dark"];
    const i = order.indexOf(theme);
    const next = order[(i + 1) % order.length];
    setTheme(next);
  }, [theme, setTheme]);

  return (
    <ThemeContext.Provider value={{ theme, resolved, setTheme, toggle }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
