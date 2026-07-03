import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Heart, Loader2, Lock, Eye, EyeOff } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../i18n/LangContext";
import { toast } from "sonner";

export default function Login() {
  const { t } = useLang();
  const { login } = useAuth();
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!password) return;
    setLoading(true);
    try {
      await login(password);
      toast.success(t("loginTitle"));
      navigate("/", { replace: true });
    } catch (err) {
      toast.error(t("invalidPassword"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative flex min-h-[calc(100vh-72px)] items-center justify-center overflow-hidden px-4 py-12">
      <div
        className="absolute inset-0 -z-10 opacity-60"
        style={{
          backgroundImage:
            "url(https://images.pexels.com/photos/29506612/pexels-photo-29506612.jpeg)",
          backgroundSize: "cover",
          backgroundPosition: "center",
        }}
      />
      <div className="absolute inset-0 -z-10 bg-[#0f1117]/85" />
      <div className="absolute inset-0 -z-10 bg-gradient-to-b from-[#0f1117]/40 via-transparent to-[#0f1117]" />

      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
        className="dc-card w-full max-w-md p-8 sm:p-10 shadow-[0_20px_70px_rgba(253,38,122,0.18)]"
      >
        <div className="mb-8 flex flex-col items-center text-center">
          <motion.div
            initial={{ scale: 0.7, rotate: -10 }}
            animate={{ scale: 1, rotate: 0 }}
            transition={{ delay: 0.15, duration: 0.5 }}
            className="mb-4 flex h-16 w-16 items-center justify-center rounded-3xl dc-gradient-bg shadow-[0_12px_40px_rgba(253,38,122,0.4)]"
          >
            <Heart className="h-7 w-7 text-white" fill="white" strokeWidth={2.5} />
          </motion.div>
          <h1 className="font-display text-3xl font-bold tracking-tight text-white">
            <span className="dc-gradient-text">AI Dating Coach</span>
          </h1>
          <p className="mt-2 text-sm text-[#a8adbd]">{t("loginSubtitle")}</p>
        </div>

        <form onSubmit={onSubmit} className="space-y-5" data-testid="login-form">
          <div>
            <label className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#a8adbd]">
              <Lock className="h-3.5 w-3.5" />
              {t("password")}
            </label>
            <div className="relative">
              <input
                data-testid="login-password-input"
                type={show ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-2xl border border-[#222636] bg-[#0f1117] px-4 py-3.5 pr-12 text-white outline-none transition-all placeholder:text-[#a8adbd]/40 focus:border-[#ff4458] focus:ring-2 focus:ring-[#ff4458]/30"
                placeholder="••••••••"
                autoFocus
              />
              <button
                type="button"
                onClick={() => setShow((s) => !s)}
                data-testid="toggle-password-visibility"
                className="absolute right-3 top-1/2 -translate-y-1/2 text-[#a8adbd] hover:text-white"
                tabIndex={-1}
              >
                {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            data-testid="login-submit-button"
            disabled={loading || !password}
            className="group flex w-full items-center justify-center gap-2 rounded-full dc-gradient-bg px-6 py-3.5 font-display font-semibold text-white shadow-[0_10px_30px_rgba(253,38,122,0.35)] transition-all hover:-translate-y-0.5 hover:shadow-[0_14px_36px_rgba(253,38,122,0.5)] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Heart className="h-4 w-4" fill="white" />
            )}
            <span>{loading ? t("loading") : t("login")}</span>
          </button>
        </form>
      </motion.div>
    </div>
  );
}
