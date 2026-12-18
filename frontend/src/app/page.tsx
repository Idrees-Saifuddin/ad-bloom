"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:7860";

type StyleKey = "luxury" | "festive" | "minimal" | "sale" | "outdoor";
type PlatformKey = "instagram_post" | "instagram_story" | "facebook_ad" | "daraz_listing";
type LanguageKey = "en" | "ur" | "bilingual";
type JobStatus = "processing" | "done" | "error";

type PickedImage = {
  id: string;
  file: File;
  url: string;
  label: string;
};

type JobResponse = {
  status: JobStatus;
  original_url?: string | null;
  cutout_url?: string | null;
  ad_url?: string | null;
  headline?: string | null;
  professional_description?: string | null;
  caption?: string | null;
  hashtags?: string[] | null;
  seo_keywords?: string[] | null;
  cta?: string | null;
  badge?: string | null;
  discount_badge?: string | null;
  original_price?: number | null;
  discounted_price?: number | null;
  currency?: string | null;
  error?: string | null;
};

const STYLES: { key: StyleKey; label: string; gradient: string; dot: string }[] = [
  { key: "luxury", label: "Luxury", gradient: "from-amber-300/20 to-slate-900", dot: "bg-amber-300" },
  { key: "festive", label: "Festive", gradient: "from-emerald-300/20 to-red-950", dot: "bg-emerald-300" },
  { key: "minimal", label: "Minimal", gradient: "from-stone-100/25 to-stone-500/20", dot: "bg-stone-200" },
  { key: "sale", label: "Sale", gradient: "from-red-400/25 to-amber-300/20", dot: "bg-red-400" },
  { key: "outdoor", label: "Outdoor", gradient: "from-sky-300/20 to-emerald-500/20", dot: "bg-sky-300" },
];

const PLATFORMS: { key: PlatformKey; label: string }[] = [
  { key: "instagram_post", label: "Instagram Post (1:1)" },
  { key: "instagram_story", label: "Instagram Story (9:16)" },
  { key: "facebook_ad", label: "Facebook Ad (1200x628)" },
  { key: "daraz_listing", label: "Daraz Product Listing" },
];

const LANGUAGES: { key: LanguageKey; label: string }[] = [
  { key: "en", label: "English" },
  { key: "ur", label: "Urdu" },
  { key: "bilingual", label: "Urdu + English Bilingual" },
];

const PROGRESS_STEPS = [
  "Uploading your product angles…",
  "Lifting the product off its background…",
  "Reading shape, color and category…",
  "Writing copy, hashtags and SEO keywords…",
  "Composing the final ad canvas…",
];

const inputClass =
  "w-full rounded-xl border border-slate-700/80 bg-slate-950/60 px-3.5 py-2.5 text-sm text-slate-100 outline-none transition placeholder:text-slate-500 focus:border-emerald-400/70 focus:ring-2 focus:ring-emerald-400/15";
const labelClass = "mb-1.5 block text-[11px] font-semibold uppercase tracking-[.14em] text-slate-400";

function IconSpark({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
      <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z" strokeLinejoin="round" />
      <path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z" strokeLinejoin="round" />
    </svg>
  );
}

function IconUpload({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
      <path d="M12 16V4m0 0L8 8m4-4 4 4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" strokeLinecap="round" />
    </svg>
  );
}

function IconTrash({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
      <path d="M4 7h16M9 7V5h6v2m3 0-1 13H7L6 7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function IconDownload({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
      <path d="M12 4v12m0 0 4-4m-4 4-4-4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M5 19h14" strokeLinecap="round" />
    </svg>
  );
}

function IconShare({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
      <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12Z" strokeLinejoin="round" />
    </svg>
  );
}

function IconCopy({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
      <rect x="9" y="9" width="11" height="11" rx="2" />
      <path d="M15 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h3" />
    </svg>
  );
}

function IconCheck({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="m5 12 4 4 10-10" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function absoluteUrl(url?: string | null) {
  if (!url) return "";
  if (/^https?:\/\//i.test(url)) return url;
  return `${API_URL}${url.startsWith("/") ? url : `/${url}`}`;
}

function createDemoWatchFile(): Promise<File> {
  return new Promise((resolve, reject) => {
    const canvas = document.createElement("canvas");
    canvas.width = 900;
    canvas.height = 900;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      reject(new Error("Canvas is not available"));
      return;
    }

    const bg = ctx.createLinearGradient(0, 0, 900, 900);
    bg.addColorStop(0, "#e8eef5");
    bg.addColorStop(1, "#9fb0c4");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 900, 900);

    ctx.save();
    ctx.translate(450, 450);
    ctx.rotate(-0.12);

    ctx.fillStyle = "#3a2b22";
    ctx.beginPath();
    ctx.roundRect(-118, -410, 236, 300, 34);
    ctx.fill();
    ctx.beginPath();
    ctx.roundRect(-118, 110, 236, 300, 34);
    ctx.fill();

    ctx.strokeStyle = "rgba(255,255,255,.14)";
    ctx.lineWidth = 5;
    for (let i = -350; i <= 350; i += 46) {
      ctx.beginPath();
      ctx.moveTo(-104, i);
      ctx.lineTo(104, i);
      ctx.stroke();
    }

    const crown = ctx.createLinearGradient(175, -30, 235, 30);
    crown.addColorStop(0, "#8d949c");
    crown.addColorStop(0.5, "#e6ebef");
    crown.addColorStop(1, "#7c848d");
    ctx.fillStyle = crown;
    ctx.beginPath();
    ctx.roundRect(158, -26, 62, 52, 12);
    ctx.fill();

    const caseGradient = ctx.createLinearGradient(-190, -190, 190, 190);
    caseGradient.addColorStop(0, "#f5f7f9");
    caseGradient.addColorStop(0.35, "#9ba5af");
    caseGradient.addColorStop(0.6, "#e4e9ee");
    caseGradient.addColorStop(1, "#6c7580");
    ctx.fillStyle = caseGradient;
    ctx.beginPath();
    ctx.arc(0, 0, 200, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#111820";
    ctx.beginPath();
    ctx.arc(0, 0, 168, 0, Math.PI * 2);
    ctx.fill();

    const dial = ctx.createRadialGradient(-60, -70, 20, 0, 0, 165);
    dial.addColorStop(0, "#22303f");
    dial.addColorStop(1, "#0a1018");
    ctx.fillStyle = dial;
    ctx.beginPath();
    ctx.arc(0, 0, 160, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = "#d8e2ec";
    ctx.lineWidth = 4;
    for (let i = 0; i < 12; i += 1) {
      const angle = (i / 12) * Math.PI * 2;
      const inner = i % 3 === 0 ? 118 : 132;
      ctx.beginPath();
      ctx.moveTo(Math.sin(angle) * inner, -Math.cos(angle) * inner);
      ctx.lineTo(Math.sin(angle) * 146, -Math.cos(angle) * 146);
      ctx.stroke();
    }

    ctx.fillStyle = "#e8eef5";
    ctx.font = "bold 30px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("CHRONO", 0, -62);
    ctx.font = "18px sans-serif";
    ctx.fillStyle = "#9fb2c6";
    ctx.fillText("EDGE · AUTOMATIC", 0, 82);

    ctx.strokeStyle = "#f8fafc";
    ctx.lineWidth = 9;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(0, -100);
    ctx.stroke();

    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 12;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(96, 56);
    ctx.stroke();

    ctx.strokeStyle = "#ef4444";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(-104, -64);
    ctx.stroke();

    ctx.fillStyle = "#f8fafc";
    ctx.beginPath();
    ctx.arc(0, 0, 10, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();

    canvas.toBlob((blob) => {
      if (!blob) {
        reject(new Error("Could not create demo image"));
        return;
      }
      resolve(new File([blob], "chrono-edge-demo.png", { type: "image/png" }));
    }, "image/png");
  });
}

export default function Home() {
  const [health, setHealth] = useState<"checking" | "ready" | "offline">("checking");
  const [productImages, setProductImages] = useState<PickedImage[]>([]);
  const [referenceImages, setReferenceImages] = useState<PickedImage[]>([]);
  const [draggingProduct, setDraggingProduct] = useState(false);
  const [draggingReference, setDraggingReference] = useState(false);
  const [productName, setProductName] = useState("");
  const [rawDescription, setRawDescription] = useState("");
  const [currency, setCurrency] = useState("PKR");
  const [originalPrice, setOriginalPrice] = useState("");
  const [discountedPrice, setDiscountedPrice] = useState("");
  const [isInteractive, setIsInteractive] = useState(false);
  const [style, setStyle] = useState<StyleKey>("luxury");
  const [platform, setPlatform] = useState<PlatformKey>("instagram_post");
  const [language, setLanguage] = useState<LanguageKey>("en");
  const [busy, setBusy] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);
  const [jobId, setJobId] = useState<string | null>(null);
  const [result, setResult] = useState<JobResponse | null>(null);
  const [headline, setHeadline] = useState("");
  const [caption, setCaption] = useState("");
  const [professionalDescription, setProfessionalDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [compareValue, setCompareValue] = useState(50);
  const [isDownloading, setIsDownloading] = useState(false);

  const productInputRef = useRef<HTMLInputElement>(null);
  const referenceInputRef = useRef<HTMLInputElement>(null);
  const urlsRef = useRef<Set<string>>(new Set());
  const runTokenRef = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_URL}/health`, { signal: controller.signal, cache: "no-store" })
      .then((response) => setHealth(response.ok ? "ready" : "offline"))
      .catch(() => setHealth("offline"));
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const urls = urlsRef.current;
    return () => {
      runTokenRef.current += 1;
      urls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, []);

  const registerUrl = useCallback((url: string) => {
    urlsRef.current.add(url);
  }, []);

  const releaseUrl = useCallback((url: string) => {
    URL.revokeObjectURL(url);
    urlsRef.current.delete(url);
  }, []);

  const makePickedImages = useCallback(
    (files: File[], currentCount: number, prefix: string): PickedImage[] => {
      const labels = ["Front", "Side", "Back", "Detail"];
      return files.slice(0, 4 - currentCount).map((file, index) => {
        const url = URL.createObjectURL(file);
        registerUrl(url);
        return {
          id: `${prefix}-${Date.now()}-${index}-${Math.random().toString(16).slice(2)}`,
          file,
          url,
          label: labels[currentCount + index] ?? `Angle ${currentCount + index + 1}`,
        };
      });
    },
    [registerUrl],
  );

  const addProductFiles = useCallback(
    (files: File[]) => {
      const images = files.filter((file) => file.type.startsWith("image/"));
      if (!images.length) return;
      setProductImages((previous) => [...previous, ...makePickedImages(images, previous.length, "product")]);
      setError(null);
    },
    [makePickedImages],
  );

  const addReferenceFiles = useCallback(
    (files: File[]) => {
      const images = files.filter((file) => file.type.startsWith("image/"));
      if (!images.length) return;
      setReferenceImages((previous) => [...previous, ...makePickedImages(images, previous.length, "reference")]);
      setError(null);
    },
    [makePickedImages],
  );

  const removeProductImage = (id: string) => {
    setProductImages((previous) => {
      const target = previous.find((item) => item.id === id);
      if (target) releaseUrl(target.url);
      return previous.filter((item) => item.id !== id).map((item, index) => ({
        ...item,
        label: ["Front", "Side", "Back", "Detail"][index] ?? `Angle ${index + 1}`,
      }));
    });
  };

  const removeReferenceImage = (id: string) => {
    setReferenceImages((previous) => {
      const target = previous.find((item) => item.id === id);
      if (target) releaseUrl(target.url);
      return previous.filter((item) => item.id !== id);
    });
  };

  const loadDemo = useCallback(async () => {
    try {
      setError(null);
      const file = await createDemoWatchFile();
      const url = URL.createObjectURL(file);
      registerUrl(url);
      productImages.forEach((item) => releaseUrl(item.url));
      setProductImages([
        {
          id: `demo-${Date.now()}`,
          file,
          url,
          label: "Front",
        },
      ]);
      setProductName("Chrono Edge Luxury Watch");
      setRawDescription(
        "Stainless steel waterproof analog watch with 1-year machine warranty and leather strap",
      );
      setOriginalPrice("8500");
      setDiscountedPrice("5999");
      setCurrency("PKR");
      setStyle("luxury");
      setCompareValue(50);
    } catch (demoError) {
      setError(demoError instanceof Error ? demoError.message : "Could not create the demo image");
    }
  }, [productImages, registerUrl, releaseUrl]);

  const discountPercent = useMemo(() => {
    const original = Number(originalPrice);
    const discounted = Number(discountedPrice);
    if (!Number.isFinite(original) || !Number.isFinite(discounted) || original <= 0 || discounted < 0 || discounted >= original) {
      return null;
    }
    return Math.round(((original - discounted) / original) * 100);
  }, [originalPrice, discountedPrice]);

  const priceLabel = useMemo(() => {
    const discounted = Number(discountedPrice);
    if (!Number.isFinite(discounted)) return currency;
    return `${currency} ${discounted.toLocaleString()}`;
  }, [currency, discountedPrice]);

  const beforeUrl = productImages[0]?.url ?? null;
  const afterUrl = result?.ad_url ? absoluteUrl(result.ad_url) : null;
  const displayHeadline = headline || result?.headline || "";
  const displayCaption = caption || result?.caption || "";
  const displayDescription = professionalDescription || result?.professional_description || "";
  const displayHashtags = result?.hashtags ?? [];
  const displayKeywords = result?.seo_keywords ?? [];

  const comparisonStyle = useMemo<CSSProperties>(() => {
    if (platform === "instagram_story") {
      return { height: "min(62vh, 560px)", aspectRatio: "9 / 16" };
    }
    return { width: "100%", maxWidth: 560, aspectRatio: platform === "facebook_ad" ? "1200 / 628" : "1 / 1" };
  }, [platform]);

  const copyToClipboard = async (key: string, value: string) => {
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = value;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      textarea.remove();
    }
    setCopiedKey(key);
    window.setTimeout(() => setCopiedKey((current) => (current === key ? null : current)), 1600);
  };

  const handleGenerate = async () => {
    if (!productImages.length) {
      setError("Add at least one product photo before generating.");
      return;
    }
    if (!productName.trim()) {
      setError("Enter a product name before generating.");
      return;
    }

    const token = ++runTokenRef.current;
    setBusy(true);
    setError(null);
    setResult(null);
    setHeadline("");
    setCaption("");
    setProfessionalDescription("");
    setJobId(null);
    setStepIndex(0);
    setCompareValue(50);

    const formData = new FormData();
    productImages.forEach((item, index) => {
      formData.append("product_images", item.file, item.file.name);
      if (index === 0) formData.append("file", item.file, item.file.name);
    });
    referenceImages.forEach((item) => formData.append("reference_wear_images", item.file, item.file.name));
    formData.append("product_name", productName.trim());
    formData.append("raw_description", rawDescription.trim());
    formData.append("language", language);
    formData.append("currency", currency);
    formData.append("original_price", originalPrice);
    formData.append("discounted_price", discountedPrice);
    formData.append("is_interactive", String(isInteractive));
    formData.append("style", style);
    formData.append("platform", platform);

    try {
      const response = await fetch(`${API_URL}/api/generate`, { method: "POST", body: formData });
      const payload = (await response.json().catch(() => ({}))) as { job_id?: string; status?: string; detail?: string };
      if (!response.ok || !payload.job_id) {
        throw new Error(payload.detail || `Generation failed (${response.status})`);
      }

      const id = payload.job_id;
      setJobId(id);
      const startedAt = Date.now();

      for (let poll = 0; ; poll += 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 1500));
        if (runTokenRef.current !== token) return;
        if (Date.now() - startedAt > 240000) throw new Error("Generation timed out. Please try again.");

        const jobResponse = await fetch(`${API_URL}/api/jobs/${id}`, { cache: "no-store" });
        const job = (await jobResponse.json()) as JobResponse;
        if (!jobResponse.ok) throw new Error(job.error || `Job lookup failed (${jobResponse.status})`);

        setStepIndex(Math.min(poll, PROGRESS_STEPS.length - 1));

        if (job.status === "done") {
          setResult(job);
          setHeadline(job.headline ?? "");
          setCaption(job.caption ?? "");
          setProfessionalDescription(job.professional_description ?? "");
          break;
        }
        if (job.status === "error") {
          throw new Error(job.error || "The generation pipeline failed.");
        }
      }
    } catch (generateError) {
      if (runTokenRef.current === token) {
        setError(generateError instanceof Error ? generateError.message : "Something went wrong. Please try again.");
      }
    } finally {
      if (runTokenRef.current === token) setBusy(false);
    }
  };

  const downloadAd = async () => {
    if (!afterUrl) return;
    setIsDownloading(true);
    try {
      const response = await fetch(afterUrl);
      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = `ad-bloom-${jobId || Date.now()}.png`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
    } catch {
      window.open(afterUrl, "_blank", "noopener,noreferrer");
    } finally {
      setIsDownloading(false);
    }
  };

  const shareOnWhatsApp = () => {
    const original = Number(originalPrice);
    const discounted = Number(discountedPrice);
    const priceText =
      Number.isFinite(original) && Number.isFinite(discounted) && original > discounted
        ? `${currency} ${discounted.toLocaleString()} (was ${currency} ${original.toLocaleString()})`
        : priceLabel;
    const text = `*${displayHeadline || productName}*\n\n${displayCaption}\n\nPrice: ${priceText}\n${displayHashtags.join(" ")}`;
    window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank", "noopener,noreferrer");
  };

  return (
    <main className="min-h-screen px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-[1600px]">
        <header className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800/80 bg-slate-900/60 px-5 py-4 backdrop-blur">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-300 to-emerald-600 text-slate-950 shadow-glow">
              <IconSpark />
            </div>
            <div>
              <h1 className="text-xl font-semibold tracking-tight text-white sm:text-2xl">Ad Bloom</h1>
              <p className="text-xs text-slate-400">Product photo → scroll-stopping ad</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden text-xs text-slate-500 sm:inline">FastAPI · Gemini · rembg</span>
            <button
              type="button"
              onClick={() => {
                setHealth("checking");
                fetch(`${API_URL}/health`, { cache: "no-store" })
                  .then((response) => setHealth(response.ok ? "ready" : "offline"))
                  .catch(() => setHealth("offline"));
              }}
              className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                health === "ready"
                  ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-300"
                  : health === "offline"
                    ? "border-amber-400/30 bg-amber-400/10 text-amber-300"
                    : "border-slate-700 bg-slate-800/60 text-slate-300"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  health === "ready" ? "bg-emerald-400" : health === "offline" ? "bg-amber-400" : "animate-pulseSoft bg-slate-400"
                }`}
              />
              {health === "ready" ? "API Ready" : health === "offline" ? "Backend Offline" : "Checking…"}
            </button>
          </div>
        </header>

        <div className="grid gap-6 lg:grid-cols-[minmax(380px,440px)_minmax(0,1fr)]">
          <section className="rounded-2xl border border-slate-800/80 bg-slate-900/55 p-5 backdrop-blur sm:p-6">
            <div className="mb-5 flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold text-white">Campaign Controls</h2>
                <p className="mt-0.5 text-xs text-slate-400">Everything the creative engine needs.</p>
              </div>
              <button
                type="button"
                onClick={loadDemo}
                className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/30 bg-emerald-400/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-400/20"
              >
                <IconSpark className="h-3.5 w-3.5" />
                Load Demo Watch Sample
              </button>
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <span className={labelClass + " mb-0"}>Product Images · {productImages.length}/4</span>
                <span className="text-[10px] text-slate-500">Front · Side · Back · Detail</span>
              </div>
              <div
                onDragOver={(event) => {
                  event.preventDefault();
                  setDraggingProduct(true);
                }}
                onDragLeave={() => setDraggingProduct(false)}
                onDrop={(event) => {
                  event.preventDefault();
                  setDraggingProduct(false);
                  addProductFiles(Array.from(event.dataTransfer.files));
                }}
                className={`rounded-xl border border-dashed p-4 transition ${
                  draggingProduct ? "border-emerald-400 bg-emerald-400/10" : "border-slate-700 bg-slate-950/40"
                }`}
              >
                <button
                  type="button"
                  onClick={() => productInputRef.current?.click()}
                  className="flex w-full flex-col items-center gap-1.5 py-3 text-center"
                >
                  <IconUpload className="h-6 w-6 text-emerald-300" />
                  <span className="text-sm font-medium text-slate-200">Drop product photos or click to browse</span>
                  <span className="text-xs text-slate-500">PNG, JPG or WEBP · up to 4 images</span>
                </button>
                <input
                  ref={productInputRef}
                  type="file"
                  accept="image/*"
                  multiple
                  className="hidden"
                  onChange={(event) => {
                    addProductFiles(Array.from(event.target.files ?? []));
                    event.target.value = "";
                  }}
                />

                {productImages.length > 0 && (
                  <div className="mt-3 grid grid-cols-4 gap-2">
                    {productImages.map((item, index) => (
                      <div key={item.id} className="group relative overflow-hidden rounded-lg border border-slate-700 bg-slate-900">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img src={item.url} alt={`${item.label} product view`} className="h-20 w-full object-cover" />
                        <span className="absolute bottom-0 left-0 right-0 bg-slate-950/80 px-1.5 py-1 text-center text-[10px] font-semibold text-slate-200">
                          {item.label || `Angle ${index + 1}`}
                        </span>
                        <button
                          type="button"
                          onClick={() => removeProductImage(item.id)}
                          className="absolute right-1 top-1 rounded-md bg-slate-950/80 p-1 text-slate-300 transition hover:bg-red-500 hover:text-white"
                          aria-label={`Remove ${item.label} image`}
                        >
                          <IconTrash />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="mt-5 space-y-4">
              <div>
                <label className={labelClass} htmlFor="product-name">Product Name</label>
                <input
                  id="product-name"
                  className={inputClass}
                  value={productName}
                  onChange={(event) => setProductName(event.target.value)}
                  placeholder="e.g. Chrono Edge Luxury Watch"
                />
              </div>

              <div>
                <label className={labelClass} htmlFor="raw-description">Rough Product Notes</label>
                <textarea
                  id="raw-description"
                  className={`${inputClass} min-h-[84px] resize-y`}
                  value={rawDescription}
                  onChange={(event) => setRawDescription(event.target.value)}
                  placeholder="Materials, features, warranty, audience…"
                />
              </div>

              <div>
                <span className={labelClass}>Pricing &amp; Discount</span>
                <div className="grid grid-cols-3 gap-2">
                  <select
                    aria-label="Currency"
                    className={inputClass}
                    value={currency}
                    onChange={(event) => setCurrency(event.target.value)}
                  >
                    <option value="PKR">PKR</option>
                    <option value="USD">USD</option>
                    <option value="AED">AED</option>
                  </select>
                  <input
                    aria-label="Original price"
                    className={inputClass}
                    inputMode="decimal"
                    value={originalPrice}
                    onChange={(event) => setOriginalPrice(event.target.value)}
                    placeholder="Original"
                  />
                  <input
                    aria-label="Discounted price"
                    className={inputClass}
                    inputMode="decimal"
                    value={discountedPrice}
                    onChange={(event) => setDiscountedPrice(event.target.value)}
                    placeholder="Sale price"
                  />
                </div>
                {discountPercent !== null && (
                  <div className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-amber-400/10 px-3 py-1 text-xs font-semibold text-amber-300 ring-1 ring-inset ring-amber-400/25">
                    {discountPercent}% OFF · auto discount badge
                  </div>
                )}
              </div>

              <div className="rounded-xl border border-slate-700/70 bg-slate-950/50 p-3.5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-sm font-medium text-slate-100">Human Interaction Mode</p>
                    <p className="mt-0.5 text-xs text-slate-500">Show a model wearing or naturally using the product.</p>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={isInteractive}
                    onClick={() => setIsInteractive((value) => !value)}
                    className={`relative h-6 w-11 shrink-0 rounded-full transition ${isInteractive ? "bg-emerald-500" : "bg-slate-700"}`}
                  >
                    <span
                      className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${
                        isInteractive ? "left-[22px]" : "left-0.5"
                      }`}
                    />
                  </button>
                </div>

                <div className={`grid transition-all duration-300 ${isInteractive ? "mt-3 grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0"}`}>
                  <div className="overflow-hidden">
                    <div
                      onDragOver={(event) => {
                        event.preventDefault();
                        setDraggingReference(true);
                      }}
                      onDragLeave={() => setDraggingReference(false)}
                      onDrop={(event) => {
                        event.preventDefault();
                        setDraggingReference(false);
                        addReferenceFiles(Array.from(event.dataTransfer.files));
                      }}
                      className={`rounded-lg border border-dashed p-3 ${
                        draggingReference ? "border-emerald-400 bg-emerald-400/10" : "border-slate-700 bg-slate-900/60"
                      }`}
                    >
                      <button type="button" onClick={() => referenceInputRef.current?.click()} className="flex w-full items-center justify-center gap-2 text-xs text-slate-300">
                        <IconUpload className="h-4 w-4 text-emerald-300" />
                        Add reference wear photos ({referenceImages.length}/4)
                      </button>
                      <input
                        ref={referenceInputRef}
                        type="file"
                        accept="image/*"
                        multiple
                        className="hidden"
                        onChange={(event) => {
                          addReferenceFiles(Array.from(event.target.files ?? []));
                          event.target.value = "";
                        }}
                      />
                      <p className="mt-2 text-center text-[11px] leading-relaxed text-slate-500">
                        Optional: Upload photos showing how it&apos;s worn. Leave empty for laptops, books, or gadgets—AI will automatically show a model reading, typing, or using it.
                      </p>
                      {referenceImages.length > 0 && (
                        <div className="mt-3 grid grid-cols-4 gap-2">
                          {referenceImages.map((item) => (
                            <div key={item.id} className="relative overflow-hidden rounded-md border border-slate-700">
                              {/* eslint-disable-next-line @next/next/no-img-element */}
                              <img src={item.url} alt="Reference wear" className="h-14 w-full object-cover" />
                              <button
                                type="button"
                                onClick={() => removeReferenceImage(item.id)}
                                className="absolute right-0.5 top-0.5 rounded bg-slate-950/80 p-0.5 text-slate-300 hover:text-white"
                                aria-label="Remove reference image"
                              >
                                <IconTrash />
                              </button>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              <div>
                <span className={labelClass}>Creative Style</span>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-5 lg:grid-cols-5">
                  {STYLES.map((item) => (
                    <button
                      key={item.key}
                      type="button"
                      onClick={() => setStyle(item.key)}
                      className={`relative overflow-hidden rounded-xl border px-2 py-3 text-left transition ${
                        style === item.key
                          ? "border-emerald-400/70 bg-emerald-400/10"
                          : "border-slate-700 bg-slate-950/40 hover:border-slate-600"
                      }`}
                    >
                      <span className={`absolute inset-0 bg-gradient-to-br ${item.gradient} opacity-60`} />
                      <span className="relative flex items-center gap-1.5 text-xs font-semibold text-white">
                        <span className={`h-2 w-2 rounded-full ${item.dot}`} />
                        {item.label}
                      </span>
                      {style === item.key && (
                        <span className="absolute right-1.5 top-1.5 text-emerald-300">
                          <IconCheck className="h-3.5 w-3.5" />
                        </span>
                      )}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className={labelClass} htmlFor="platform">Platform Format</label>
                  <select
                    id="platform"
                    className={inputClass}
                    value={platform}
                    onChange={(event) => setPlatform(event.target.value as PlatformKey)}
                  >
                    {PLATFORMS.map((item) => (
                      <option key={item.key} value={item.key}>{item.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className={labelClass} htmlFor="language">Language</label>
                  <select
                    id="language"
                    className={inputClass}
                    value={language}
                    onChange={(event) => setLanguage(event.target.value as LanguageKey)}
                  >
                    {LANGUAGES.map((item) => (
                      <option key={item.key} value={item.key}>{item.label}</option>
                    ))}
                  </select>
                </div>
              </div>

              <button
                type="button"
                onClick={handleGenerate}
                disabled={busy}
                className="group relative flex w-full items-center justify-center gap-2 overflow-hidden rounded-xl bg-gradient-to-r from-emerald-400 to-teal-500 px-4 py-3 text-sm font-bold text-slate-950 shadow-glow transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {busy && <span className="absolute inset-0 animate-shimmer bg-gradient-to-r from-transparent via-white/40 to-transparent" />}
                <IconSpark className="relative h-4 w-4" />
                <span className="relative">{busy ? "Generating…" : "Generate Ad"}</span>
              </button>

              {busy && (
                <div className="rounded-xl border border-emerald-400/20 bg-emerald-400/5 p-3.5">
                  <div className="mb-2 flex items-center gap-2 text-xs font-medium text-emerald-200">
                    <span className="h-2 w-2 animate-pulseSoft rounded-full bg-emerald-400" />
                    {PROGRESS_STEPS[stepIndex]}
                    {jobId && <span className="ml-auto font-mono text-[10px] text-slate-500">{jobId.slice(0, 8)}</span>}
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-teal-400 transition-all duration-700"
                      style={{ width: `${18 + stepIndex * 19}%` }}
                    />
                  </div>
                </div>
              )}

              {error && (
                <div role="alert" className="rounded-xl border border-red-400/30 bg-red-500/10 px-3.5 py-3 text-xs leading-relaxed text-red-200">
                  {error}
                </div>
              )}
            </div>
          </section>

          <section className="rounded-2xl border border-slate-800/80 bg-slate-900/55 p-5 backdrop-blur sm:p-6">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-white">Result &amp; SEO Studio</h2>
                <p className="mt-0.5 text-xs text-slate-400">Preview, refine and ship your creative.</p>
              </div>
              {result && (
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={downloadAd}
                    disabled={isDownloading}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-400 px-3 py-2 text-xs font-bold text-slate-950 transition hover:bg-emerald-300 disabled:opacity-60"
                  >
                    <IconDownload />
                    {isDownloading ? "Preparing…" : "Download Ad PNG"}
                  </button>
                  <button
                    type="button"
                    onClick={shareOnWhatsApp}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/30 bg-emerald-400/10 px-3 py-2 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-400/20"
                  >
                    <IconShare />
                    Share on WhatsApp
                  </button>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-950/50 p-3 sm:p-4">
              {!afterUrl || !beforeUrl ? (
                <div className="flex h-[min(58vh,540px)] flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-slate-700 text-center">
                  <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-800/70 text-slate-400">
                    <IconSpark className="h-7 w-7" />
                  </div>
                  <p className="text-sm font-medium text-slate-300">Your ad preview will appear here</p>
                  <p className="max-w-xs text-xs leading-relaxed text-slate-500">
                    Add a product photo, choose a style, then hit Generate Ad to compare raw vs. finished creative.
                  </p>
                </div>
              ) : (
                <div className="flex min-h-[min(62vh,560px)] items-center justify-center">
                  <div className="relative overflow-hidden rounded-xl ring-1 ring-slate-700" style={comparisonStyle}>
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={beforeUrl} alt="Original product photo" className="absolute inset-0 h-full w-full bg-slate-900 object-contain" />
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={afterUrl}
                      alt="Generated ad creative"
                      className="absolute inset-0 h-full w-full bg-slate-900 object-contain"
                      style={{ clipPath: `inset(0 0 0 ${compareValue}%)` }}
                    />
                    <div
                      className="pointer-events-none absolute inset-y-0 z-10 w-0.5 bg-white/90 shadow-[0_0_16px_rgba(255,255,255,.7)]"
                      style={{ left: `${compareValue}%` }}
                    >
                      <span className="absolute left-1/2 top-1/2 flex h-10 w-10 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-slate-950/80 text-[10px] font-bold text-white">
                        ↔
                      </span>
                    </div>
                    <span className="absolute left-3 top-3 z-20 rounded-full bg-slate-950/75 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-200">
                      Before
                    </span>
                    <span className="absolute right-3 top-3 z-20 rounded-full bg-emerald-400/90 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-950">
                      After
                    </span>
                    <input
                      aria-label="Before and after comparison"
                      type="range"
                      min={0}
                      max={100}
                      value={compareValue}
                      onChange={(event) => setCompareValue(Number(event.target.value))}
                      className="compare-range absolute inset-0 z-20 h-full w-full cursor-ew-resize"
                    />
                  </div>
                </div>
              )}
            </div>

            {result && (
              <div className="mt-4 grid gap-4 xl:grid-cols-2">
                <CopyCard
                  title="Ad Headline & Social Caption"
                  copied={copiedKey === "copy-block"}
                  onCopy={() => copyToClipboard("copy-block", `${displayHeadline}\n\n${displayCaption}\n\n${displayHashtags.join(" ")}`)}
                >
                  <input
                    aria-label="Ad headline"
                    className={`${inputClass} font-semibold text-white`}
                    value={displayHeadline}
                    onChange={(event) => setHeadline(event.target.value)}
                  />
                  <textarea
                    aria-label="Social caption"
                    className={`${inputClass} mt-2 min-h-[110px] resize-y`}
                    value={displayCaption}
                    onChange={(event) => setCaption(event.target.value)}
                  />
                </CopyCard>

                <CopyCard
                  title="Polished Professional Description"
                  copied={copiedKey === "description"}
                  onCopy={() => copyToClipboard("description", displayDescription)}
                >
                  <textarea
                    aria-label="Professional description"
                    className={`${inputClass} min-h-[168px] resize-y`}
                    value={displayDescription}
                    onChange={(event) => setProfessionalDescription(event.target.value)}
                    placeholder="The AI-refined product description will appear here."
                  />
                </CopyCard>

                <CopyCard
                  title="Hashtags & SEO Keywords"
                  copied={copiedKey === "tags"}
                  onCopy={() => copyToClipboard("tags", [...displayHashtags, ...displayKeywords].join(" "))}
                >
                  <p className="mb-2 text-[10px] font-semibold uppercase tracking-[.14em] text-slate-500">Hashtags</p>
                  <div className="flex flex-wrap gap-1.5">
                    {displayHashtags.length ? (
                      displayHashtags.map((tag) => (
                        <button
                          key={tag}
                          type="button"
                          onClick={() => copyToClipboard(`tag-${tag}`, tag)}
                          className="rounded-full border border-emerald-400/25 bg-emerald-400/10 px-2.5 py-1 text-xs text-emerald-200 transition hover:bg-emerald-400/20"
                        >
                          {tag}
                        </button>
                      ))
                    ) : (
                      <span className="text-xs text-slate-500">No hashtags returned by this backend version.</span>
                    )}
                  </div>
                  <p className="mb-2 mt-4 text-[10px] font-semibold uppercase tracking-[.14em] text-slate-500">SEO Keywords</p>
                  <div className="flex flex-wrap gap-1.5">
                    {displayKeywords.length ? (
                      displayKeywords.map((keyword) => (
                        <button
                          key={keyword}
                          type="button"
                          onClick={() => copyToClipboard(`keyword-${keyword}`, keyword)}
                          className="rounded-full border border-sky-400/25 bg-sky-400/10 px-2.5 py-1 text-xs text-sky-200 transition hover:bg-sky-400/20"
                        >
                          {keyword}
                        </button>
                      ))
                    ) : (
                      <span className="text-xs text-slate-500">No SEO keywords returned by this backend version.</span>
                    )}
                  </div>
                </CopyCard>

                <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
                  <p className="text-[10px] font-semibold uppercase tracking-[.14em] text-slate-500">Pricing Snapshot</p>
                  <div className="mt-3 flex flex-wrap items-end gap-3">
                    <div>
                      <p className="text-xs text-slate-500">Sale price</p>
                      <p className="text-2xl font-bold text-emerald-300">
                        {currency} {Number(discountedPrice || result.discounted_price || 0).toLocaleString()}
                      </p>
                    </div>
                    {Number(originalPrice) > Number(discountedPrice) && (
                      <p className="pb-1 text-sm text-slate-500 line-through">
                        {currency} {Number(originalPrice).toLocaleString()}
                      </p>
                    )}
                    {(discountPercent !== null || result.discount_badge) && (
                      <span className="mb-1 rounded-full bg-amber-400/15 px-3 py-1 text-xs font-bold text-amber-300">
                        {result.discount_badge || `${discountPercent}% OFF`}
                      </span>
                    )}
                  </div>
                  <p className="mt-3 text-xs text-slate-500">
                    CTA: <span className="font-semibold text-slate-300">{result.cta || "Shop Now"}</span>
                    {result.badge ? ` · Badge: ${result.badge}` : ""}
                  </p>
                </div>
              </div>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}

function CopyCard({
  title,
  copied,
  onCopy,
  children,
}: {
  title: string;
  copied: boolean;
  onCopy: () => void;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h3 className="text-xs font-semibold uppercase tracking-[.12em] text-slate-300">{title}</h3>
        <button
          type="button"
          onClick={onCopy}
          className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-[11px] font-semibold transition ${
            copied
              ? "border-emerald-400/40 bg-emerald-400/15 text-emerald-300"
              : "border-slate-700 bg-slate-800/60 text-slate-300 hover:border-emerald-400/40"
          }`}
        >
          {copied ? <IconCheck /> : <IconCopy />}
          {copied ? "Copied!" : "Copy"}
        </button>
      </div>
      {children}
    </div>
  );
}
