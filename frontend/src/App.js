import "@/App.css";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { Toaster } from "sonner";

import { AuthProvider } from "@/context/AuthContext";
import { LangProvider } from "@/i18n/LangContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { TopBar } from "@/components/TopBar";
import { Footer } from "@/components/Footer";
import { CookieBanner } from "@/components/CookieBanner";

import Landing from "@/pages/Landing";
import Dashboard from "@/pages/Dashboard";
import Analyze from "@/pages/Analyze";
import AnalyzePremium from "@/pages/AnalyzePremium";
import Premium from "@/pages/Premium";
import BillingSuccess from "@/pages/BillingSuccess";
import Report from "@/pages/Report";
import History from "@/pages/History";
import SharedReport from "@/pages/SharedReport";
import Privacy from "@/pages/legal/Privacy";
import Terms from "@/pages/legal/Terms";
import Cookies from "@/pages/legal/Cookies";

function Shell() {
  const loc = useLocation();
  const isLanding = loc.pathname === "/";
  return (
    <div className="flex min-h-screen flex-col bg-[var(--dc-bg)] text-[var(--dc-text)]">
      <TopBar />
      <main className="flex-1">
        <Routes>
          {/* Public landing */}
          <Route path="/" element={<Landing />} />

          {/* Public utility routes */}
          <Route path="/share/:token" element={<SharedReport />} />
          <Route path="/legal/privacy" element={<Privacy />} />
          <Route path="/legal/terms" element={<Terms />} />
          <Route path="/legal/cookies" element={<Cookies />} />

          {/* App — fully public (open access) */}
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/analyze" element={<Analyze />} />
          <Route path="/analyze/premium" element={<AnalyzePremium />} />
          <Route path="/premium" element={<Premium />} />
          <Route path="/billing/success" element={<BillingSuccess />} />
          <Route path="/report/:id" element={<Report />} />
          <Route path="/history" element={<History />} />
        </Routes>
      </main>
      {!isLanding && <Footer />}
      <CookieBanner />
      <Toaster theme="dark" position="top-center"
        toastOptions={{ style: { background: "#181b24", border: "1px solid #222636", color: "#fff" } }} />
    </div>
  );
}

function App() {
  return (
    <BrowserRouter basename="/tinder3">
      <ThemeProvider>
        <LangProvider>
          <AuthProvider>
            <Shell />
          </AuthProvider>
        </LangProvider>
      </ThemeProvider>
    </BrowserRouter>
  );
}

export default App;
