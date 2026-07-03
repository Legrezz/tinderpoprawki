import { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { motion, AnimatePresence } from "framer-motion";
import {
  MessageCircle,
  User,
  Camera,
  Layers,
  UploadCloud,
  X,
  Loader2,
  Sparkles,
  ArrowLeft,
  Plus,
  Heart,
  Flame,
} from "lucide-react";
import { API, authHeaders } from "../context/AuthContext";
import { useLang } from "../i18n/LangContext";
import { toast } from "sonner";
import { StreamingProgress } from "../components/StreamingProgress";

const MAX_FILES = 4;
const MAX_BYTES = 8 * 1024 * 1024;
const ALLOWED = ["image/jpeg", "image/jpg", "image/png", "image/webp"];

function compressImage(file, maxDim = 1600, quality = 0.85) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = new Image();
      img.onload = () => {
        let { width, height } = img;
        const scale = Math.min(1, maxDim / Math.max(width, height));
        width = Math.round(width * scale);
        height = Math.round(height * scale);
        const canvas = document.createElement("canvas");
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, width, height);
        canvas.toBlob(
          (blob) => {
            if (!blob) return reject(new Error("compress failed"));
            const out = new File([blob], file.name.replace(/\.[^.]+$/, ".jpg"), {
              type: "image/jpeg",
            });
            resolve(out);
          },
          "image/jpeg",
          quality
        );
      };
      img.onerror = reject;
      img.src = e.target.result;
    };
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

export default function Analyze() {
  const { t, lang } = useLang();
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  const [mode, setMode] = useState("conversation");
  const [contactName, setContactName] = useState("");
  const [text, setText] = useState("");
  const [files, setFiles] = useState([]); // {file, preview}
  const [noPressure, setNoPressure] = useState(false);
  const [moreFlirty, setMoreFlirty] = useState(false);
  const [loading, setLoading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [streamText, setStreamText] = useState("");
  const [streamPhase, setStreamPhase] = useState("idle");

  const modes = [
    { key: "conversation", icon: MessageCircle, label: t("modeConversation"), desc: t("modeConversationDesc") },
    { key: "profile", icon: User, label: t("modeProfile"), desc: t("modeProfileDesc") },
    { key: "photos", icon: Camera, label: t("modePhotos"), desc: t("modePhotosDesc") },
    { key: "full", icon: Layers, label: t("modeFull"), desc: t("modeFullDesc") },
  ];

  const onFiles = async (incoming) => {
    const accepted = [];
    for (const f of Array.from(incoming || [])) {
      if (!ALLOWED.includes(f.type)) {
        toast.error(`${f.name}: unsupported type`);
        continue;
      }
      if (f.size > MAX_BYTES * 2) {
        toast.error(`${f.name}: file too large`);
        continue;
      }
      try {
        const compressed = await compressImage(f);
        accepted.push({ file: compressed, preview: URL.createObjectURL(compressed) });
      } catch {
        toast.error(`${f.name}: compress failed`);
      }
      if (files.length + accepted.length >= MAX_FILES) break;
    }
    setFiles((prev) => [...prev, ...accepted].slice(0, MAX_FILES));
  };

  const removeFile = (idx) => {
    setFiles((prev) => {
      URL.revokeObjectURL(prev[idx]?.preview);
      return prev.filter((_, i) => i !== idx);
    });
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    onFiles(e.dataTransfer.files);
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!text.trim() && files.length === 0) {
      toast.error(t("contextPlaceholder"));
      return;
    }
    setLoading(true);
    setStreamText("");
    setStreamPhase("starting");
    try {
      const fd = new FormData();
      fd.append("mode", mode);
      fd.append("contact_name", contactName);
      fd.append("text", text);
      fd.append("language", lang);
      fd.append("no_pressure", String(noPressure));
      fd.append("more_flirty", String(moreFlirty));
      files.forEach(({ file }) => fd.append("images", file));

      const token = localStorage.getItem("dc_token");
      const res = await fetch(`${API}/analyze/stream`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: fd,
      });
      if (!res.ok) {
        const detail = await res.text();
        throw new Error(detail || `HTTP ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let reportId = null;
      let accumulatedText = "";

      setStreamPhase("streaming");
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        let idx;
        while ((idx = buffer.indexOf("\n\n")) !== -1) {
          const block = buffer.slice(0, idx);
          buffer = buffer.slice(idx + 2);
          const lines = block.split("\n");
          let event = "message";
          let data = "";
          for (const line of lines) {
            if (line.startsWith("event:")) event = line.slice(6).trim();
            else if (line.startsWith("data:")) data += line.slice(5).trim();
          }
          if (!data) continue;
          try {
            const payload = JSON.parse(data);
            if (event === "chunk" && payload.text) {
              accumulatedText += payload.text;
              setStreamText(accumulatedText);
            } else if (event === "done") {
              reportId = payload.id;
              setStreamPhase("done");
            } else if (event === "error") {
              throw new Error(payload.detail || "AI error");
            }
          } catch (parseErr) {
            // Non-JSON data, ignore
          }
        }
      }

      if (reportId) {
        navigate(`/report/${reportId}`);
      } else {
        throw new Error("Stream finished without report id");
      }
    } catch (err) {
      toast.error(err.message || t("analysisError"));
      setStreamPhase("error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      {/* Decorative background — stacked cards motif */}
      <div className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[420px] overflow-hidden">
        <div className="absolute -top-24 -left-24 h-[26rem] w-[26rem] rounded-full bg-gradient-to-br from-[#ff4458]/20 via-[#fd267a]/15 to-transparent blur-3xl" />
        <div className="absolute -top-32 right-0 h-[20rem] w-[20rem] rounded-full bg-gradient-to-tl from-[#fdb022]/15 via-[#ff6036]/10 to-transparent blur-3xl" />
      </div>

      <button
        onClick={() => navigate("/dashboard")}
        data-testid="back-to-dashboard"
        className="mb-6 inline-flex items-center gap-2 text-sm text-[#a8adbd] transition-colors hover:text-white"
      >
        <ArrowLeft className="h-4 w-4" />
        {t("backToDashboard")}
      </button>

      {/* Hero: title + live preview Tinder-card on the right */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-[1.2fr_1fr] lg:items-start">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-[#ff4458]/30 bg-[#ff4458]/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-[#ff4458]">
            <Flame className="h-3.5 w-3.5" />{t("standardAnalysis")}
          </div>
          <h1 className="mt-4 font-display text-4xl font-bold leading-[1.05] tracking-tight text-white sm:text-5xl">
            {t("newAnalysis")}
          </h1>
          <p className="mt-3 max-w-xl text-base leading-relaxed text-[#a8adbd]">{t("tagline")}</p>
          <div className="mt-5 flex flex-wrap gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#222636] bg-[#181b24] px-3 py-1.5 text-xs text-[#dcdde6]">
              <Camera className="h-3 w-3 text-[#ff4458]" />Vision na screenach
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#222636] bg-[#181b24] px-3 py-1.5 text-xs text-[#dcdde6]">
              <MessageCircle className="h-3 w-3 text-[#ff4458]" />Analiza rozmowy
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#222636] bg-[#181b24] px-3 py-1.5 text-xs text-[#dcdde6]">
              <Sparkles className="h-3 w-3 text-[#fdb022]" />8 metryk
            </span>
          </div>
        </motion.div>

        {/* Tinder-style live preview card */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.15, ease: [0.16, 1, 0.3, 1] }}
          className="relative mx-auto w-full max-w-xs"
          data-testid="analyze-preview-card"
        >
          <PreviewCard contactName={contactName} mode={mode} files={files} t={t} />
        </motion.div>
      </div>

      <form onSubmit={onSubmit} className="mt-10 space-y-6" data-testid="analyze-form">
        {/* Mode selector */}
        <section className="dc-card p-6 sm:p-8">
          <h2 className="mb-4 font-display text-lg font-semibold text-white">
            {t("analysisMode")}
          </h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {modes.map((m) => {
              const Icon = m.icon;
              const active = mode === m.key;
              return (
                <button
                  type="button"
                  key={m.key}
                  onClick={() => setMode(m.key)}
                  data-testid={`mode-${m.key}`}
                  className={`group relative overflow-hidden rounded-2xl border p-4 text-left transition-all ${
                    active
                      ? "border-[#ff4458] bg-gradient-to-br from-[#ff4458]/10 to-[#ff6036]/5 shadow-[0_8px_24px_rgba(253,38,122,0.2)]"
                      : "border-[#222636] bg-[#0f1117] hover:border-[#ff4458]/40"
                  }`}
                >
                  <Icon
                    className={`mb-2 h-5 w-5 ${
                      active ? "text-[#ff4458]" : "text-[#a8adbd] group-hover:text-white"
                    }`}
                  />
                  <div className="font-display text-sm font-semibold text-white">{m.label}</div>
                  <div className="mt-1 text-xs text-[#a8adbd]">{m.desc}</div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Contact name */}
        <section className="dc-card p-6 sm:p-8">
          <label className="mb-2 block text-xs font-semibold uppercase tracking-wider text-[#a8adbd]">
            {t("contactName")}
          </label>
          <input
            data-testid="contact-name-input"
            value={contactName}
            onChange={(e) => setContactName(e.target.value)}
            placeholder={t("contactPlaceholder")}
            className="w-full rounded-2xl border border-[#222636] bg-[#0f1117] px-4 py-3 text-white outline-none transition placeholder:text-[#a8adbd]/40 focus:border-[#ff4458] focus:ring-2 focus:ring-[#ff4458]/20"
          />
        </section>

        {/* Text */}
        <section className="dc-card p-6 sm:p-8">
          <label className="mb-2 block text-xs font-semibold uppercase tracking-wider text-[#a8adbd]">
            {t("contextText")}
          </label>
          <textarea
            data-testid="context-text-area"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={t("contextPlaceholder")}
            rows={8}
            className="w-full resize-y rounded-2xl border border-[#222636] bg-[#0f1117] px-4 py-3 text-white outline-none transition placeholder:text-[#a8adbd]/40 focus:border-[#ff4458] focus:ring-2 focus:ring-[#ff4458]/20"
          />
        </section>

        {/* Upload — Tinder-style numbered slots */}
        <section className="dc-card p-6 sm:p-8">
          <div className="mb-3 flex items-center justify-between">
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#a8adbd]">
              {t("uploadTitle")}
            </label>
            <span className="rounded-full bg-[#222636] px-2 py-0.5 font-mono text-[10px] text-[#a8adbd]" data-testid="upload-counter">
              {files.length}/{MAX_FILES}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4" data-testid="photo-slots">
            {Array.from({ length: MAX_FILES }).map((_, i) => {
              const f = files[i];
              const isMain = i === 0;
              const isNext = !f && files.length === i;
              return (
                <PhotoSlot
                  key={i}
                  index={i}
                  file={f}
                  isMain={isMain}
                  isNext={isNext}
                  dragOver={dragOver}
                  onClickEmpty={() => fileInputRef.current?.click()}
                  onRemove={() => removeFile(i)}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOver(true);
                  }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={onDrop}
                />
              );
            })}
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/jpg,image/png,image/webp"
              multiple
              className="hidden"
              data-testid="file-input"
              onChange={(e) => {
                onFiles(e.target.files);
                e.target.value = "";
              }}
            />
          </div>
          <p className="mt-3 text-xs text-[#a8adbd]">
            <span className="font-semibold text-[#fdb022]">#1</span> {t("uploadSlotMain")} ·
            <span className="ml-2 font-semibold text-[#dcdde6]">#2-{MAX_FILES}</span> {t("uploadSlotExtra")}
          </p>
        </section>

        {/* Modifiers */}
        <section className="dc-card p-6 sm:p-8">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Toggle
              testId="toggle-no-pressure"
              checked={noPressure}
              onChange={setNoPressure}
              label={t("noPressure")}
              hint={t("noPressureHint")}
            />
            <Toggle
              testId="toggle-more-flirty"
              checked={moreFlirty}
              onChange={setMoreFlirty}
              label={t("moreFlirty")}
              hint={t("moreFlirtyHint")}
            />
          </div>
        </section>

        <button
          type="submit"
          disabled={loading}
          data-testid="analyze-submit-button"
          className="flex w-full items-center justify-center gap-2 rounded-full dc-gradient-bg px-6 py-4 font-display text-base font-semibold text-white shadow-[0_12px_36px_rgba(253,38,122,0.35)] transition-all hover:-translate-y-0.5 hover:shadow-[0_18px_44px_rgba(253,38,122,0.5)] disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? (
            <>
              <Loader2 className="h-5 w-5 animate-spin" />
              <span>{streamPhase === "streaming" ? t("streamingProgress") : t("analyzing")}</span>
            </>
          ) : (
            <>
              <Sparkles className="h-5 w-5" />
              <span>{t("analyze")}</span>
            </>
          )}
        </button>

        {loading && (
          <section className="dc-card relative overflow-hidden p-5 sm:p-6" data-testid="stream-preview">
            <div className="absolute -right-12 -top-12 h-40 w-40 rounded-full bg-gradient-to-br from-[#ff4458]/25 to-transparent blur-2xl" />
            <div className="relative">
              <StreamingProgress phase={streamPhase} charsStreamed={streamText.length} />
              {streamText && (
                <pre
                  className="mt-4 max-h-32 overflow-auto rounded-xl bg-[#0f1117] p-3 font-mono text-[10.5px] leading-relaxed text-[#a8adbd]"
                  data-testid="stream-text"
                >
                  {streamText.slice(-1000)}
                </pre>
              )}
            </div>
          </section>
        )}
      </form>
    </div>
  );
}

function Toggle({ checked, onChange, label, hint, testId }) {
  return (
    <button
      type="button"
      onClick={() => onChange(!checked)}
      data-testid={testId}
      className={`flex items-start gap-3 rounded-2xl border p-4 text-left transition-all ${
        checked
          ? "border-[#ff4458] bg-[#ff4458]/5"
          : "border-[#222636] bg-[#0f1117] hover:border-[#ff4458]/40"
      }`}
    >
      <div
        className={`mt-0.5 flex h-5 w-9 flex-shrink-0 items-center rounded-full p-0.5 transition-colors ${
          checked ? "dc-gradient-bg" : "bg-[#222636]"
        }`}
      >
        <div
          className={`h-4 w-4 rounded-full bg-white transition-transform ${
            checked ? "translate-x-4" : "translate-x-0"
          }`}
        />
      </div>
      <div>
        <div className="font-display text-sm font-semibold text-white">{label}</div>
        <div className="text-xs text-[#a8adbd]">{hint}</div>
      </div>
    </button>
  );
}

/* ---------- Tinder-style live preview card ---------- */
function PreviewCard({ contactName, mode, files, t }) {
  const mainPhoto = files[0]?.preview;
  const stack = files.length;
  return (
    <div className="relative">
      {/* Background stacked-card silhouettes */}
      <div className="pointer-events-none absolute -left-3 -top-3 h-[360px] w-[260px] rotate-[-3deg] rounded-[28px] bg-[#222636]/40" />
      <div className="pointer-events-none absolute -right-2 -top-1 h-[360px] w-[260px] rotate-[3deg] rounded-[28px] bg-[#222636]/30" />

      <div className="relative h-[380px] w-full overflow-hidden rounded-[28px] border border-[#222636] bg-[#181b24] shadow-[0_25px_60px_rgba(253,38,122,0.18)]">
        {/* Photo area */}
        <div className="relative h-[68%] w-full overflow-hidden bg-gradient-to-br from-[#222636] to-[#0f1117]">
          {mainPhoto ? (
            <img src={mainPhoto} alt="preview" className="absolute inset-0 h-full w-full object-cover" />
          ) : (
            <div className="absolute inset-0 flex flex-col items-center justify-center text-[#6a6f80]">
              <Camera className="h-10 w-10" />
              <p className="mt-2 text-xs">{t("previewNoPhoto")}</p>
            </div>
          )}
          {/* Gradient overlay for readability */}
          <div className="absolute inset-0 bg-gradient-to-t from-[#0f1117] via-transparent to-transparent" />

          {/* Top dot indicators */}
          <div className="absolute left-3 right-3 top-3 flex gap-1">
            {Array.from({ length: 4 }).map((_, i) => (
              <span key={i} className={`h-0.5 flex-1 rounded-full transition-colors ${i < Math.max(stack, 1) ? "bg-white" : "bg-white/30"}`} />
            ))}
          </div>

          {/* Mode badge */}
          <div className="absolute left-3 top-6 rounded-full border border-white/30 bg-white/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white backdrop-blur">
            {t(`mode_${mode}`)}
          </div>

          {/* Bottom identity */}
          <div className="absolute bottom-3 left-4 right-4">
            <h3 className="font-display text-2xl font-bold text-white drop-shadow">
              {contactName?.trim() || t("previewUnnamed")}
            </h3>
            <p className="mt-0.5 flex items-center gap-1 text-xs text-white/80">
              <Heart className="h-3 w-3" fill="white" /> AI ready
            </p>
          </div>
        </div>

        {/* Lower meta strip */}
        <div className="flex h-[32%] items-center justify-around bg-[#181b24] px-4">
          <PreviewBubble icon={X} color="#fd267a" />
          <PreviewBubble icon={Sparkles} color="#fdb022" primary />
          <PreviewBubble icon={Heart} color="#32d583" />
        </div>
      </div>
    </div>
  );
}

function PreviewBubble({ icon: Icon, color, primary = false }) {
  const size = primary ? "h-12 w-12" : "h-10 w-10";
  return (
    <div
      className={`${size} flex items-center justify-center rounded-full border-2 bg-[#0f1117] shadow-md`}
      style={{ borderColor: color, boxShadow: `0 8px 20px ${color}33` }}
    >
      <Icon className="h-4 w-4" style={{ color }} fill={primary ? undefined : "currentColor"} strokeWidth={primary ? 2 : 2.5} />
    </div>
  );
}

/* ---------- Numbered photo slot ---------- */
function PhotoSlot({ index, file, isMain, isNext, dragOver, onClickEmpty, onRemove, onDragOver, onDragLeave, onDrop }) {
  if (file) {
    return (
      <div
        className="group relative overflow-hidden rounded-2xl border border-[#222636]"
        data-testid={`file-preview-${index}`}
      >
        <img src={file.preview} alt="" className="aspect-square w-full object-cover" />
        <div className="absolute left-2 top-2 flex h-6 w-6 items-center justify-center rounded-full bg-[#0f1117]/80 font-display text-[11px] font-bold text-white">
          {index + 1}
        </div>
        {isMain && (
          <div className="absolute right-2 top-2 rounded-full dc-gradient-bg px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider text-white">
            Main
          </div>
        )}
        <button
          type="button"
          onClick={onRemove}
          data-testid={`file-remove-${index}`}
          className="absolute bottom-2 right-2 flex h-7 w-7 items-center justify-center rounded-full bg-[#0f1117]/85 text-white opacity-0 transition-opacity group-hover:opacity-100"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
    );
  }
  return (
    <button
      type="button"
      onClick={onClickEmpty}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
      data-testid={`photo-slot-empty-${index}`}
      className={`flex aspect-square cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed transition-all ${
        isNext
          ? "border-[#ff4458]/70 bg-[#ff4458]/5 hover:border-[#ff4458] hover:bg-[#ff4458]/10"
          : "border-[#222636] hover:border-[#ff4458]/40"
      } ${dragOver && isNext ? "border-[#ff4458] bg-[#ff4458]/10" : ""}`}
    >
      <div className="mb-1 flex h-7 w-7 items-center justify-center rounded-full bg-[#222636] font-display text-[11px] font-bold text-[#a8adbd]">
        {index + 1}
      </div>
      <Plus className={`h-5 w-5 ${isNext ? "text-[#ff4458]" : "text-[#6a6f80]"}`} />
      {isMain && (
        <span className="mt-1 text-[9px] font-bold uppercase tracking-wider text-[#fdb022]">Main</span>
      )}
    </button>
  );
}
