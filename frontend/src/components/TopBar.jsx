import { Heart, Sun, Moon, Monitor } from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { useLang } from "../i18n/LangContext";
import { useTheme } from "../context/ThemeContext";

export function TopBar() {
  const { lang, setLang, t } = useLang();
  const { theme, setTheme, resolved } = useTheme();
  const loc = useLocation();
  const isLanding = loc.pathname === "/";

  const themeIcons = {
    system: Monitor,
    light: Sun,
    dark: Moon,
  };

  return (
    <header
      className="sticky top-0 z-40 border-b backdrop-blur-xl"
      style={{
        borderColor: "var(--dc-border)",
        background:
          resolved === "light"
            ? "rgba(250,247,245,0.85)"
            : "rgba(15,17,23,0.85)",
      }}
    >
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <Link
          to={isLanding ? "/" : "/dashboard"}
          data-testid="top-logo"
          className="group flex items-center gap-2.5"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-2xl dc-gradient-bg shadow-[0_8px_20px_rgba(253,38,122,0.35)] transition-transform group-hover:scale-105">
            <Heart className="h-4 w-4 text-white" fill="white" strokeWidth={2.5} />
          </div>
          <span
            className="font-display text-base font-bold tracking-tight"
            style={{ color: "var(--dc-text)" }}
          >
            {t("appName")}
          </span>
        </Link>

        <div className="flex items-center gap-2">
          {!isLanding && (
            <Link
              to="/dashboard"
              data-testid="top-nav-dashboard"
              className="hidden rounded-full border px-3 py-2 text-xs font-semibold transition-colors hover:border-[#ff4458]/50 sm:inline-flex"
              style={{
                borderColor: "var(--dc-border)",
                background: "var(--dc-card)",
                color: "var(--dc-muted)",
              }}
            >
              {t("dashboard")}
            </Link>
          )}

          {/* Theme toggle (system → light → dark) */}
          <div
            data-testid="theme-switcher"
            className="flex items-center rounded-full border p-1 text-xs"
            style={{
              borderColor: "var(--dc-border)",
              background: "var(--dc-card)",
            }}
          >
            {[
              { code: "system", Icon: Monitor, label: "System" },
              { code: "light", Icon: Sun, label: "Light" },
              { code: "dark", Icon: Moon, label: "Dark" },
            ].map(({ code, Icon, label }) => (
              <button
                key={code}
                onClick={() => setTheme(code)}
                data-testid={`theme-${code}`}
                aria-label={label}
                className={`flex h-7 w-7 items-center justify-center rounded-full transition-all ${
                  theme === code
                    ? "bg-gradient-to-r from-[#ff4458] to-[#ff6036] text-white shadow"
                    : "hover:bg-[var(--dc-card-light)]"
                }`}
                style={
                  theme === code
                    ? {}
                    : { color: "var(--dc-muted)" }
                }
                title={label}
              >
                <Icon className="h-3.5 w-3.5" />
              </button>
            ))}
          </div>

          {/* Language switcher */}
          <div
            data-testid="lang-switcher"
            className="flex items-center rounded-full border p-1 text-xs"
            style={{
              borderColor: "var(--dc-border)",
              background: "var(--dc-card)",
            }}
          >
            {["pl", "en"].map((code) => (
              <button
                key={code}
                onClick={() => setLang(code)}
                data-testid={`lang-${code}`}
                className={`rounded-full px-3 py-1 font-display font-semibold uppercase tracking-wider transition-all ${
                  lang === code
                    ? "bg-gradient-to-r from-[#ff4458] to-[#ff6036] text-white shadow"
                    : "hover:bg-[var(--dc-card-light)]"
                }`}
                style={lang === code ? {} : { color: "var(--dc-muted)" }}
              >
                {code}
              </button>
            ))}
          </div>
        </div>
      </div>
    </header>
  );
}
