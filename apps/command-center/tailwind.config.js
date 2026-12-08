/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          deep: "#050E1C",
          suit: "#0A1E35",
          panel: "#0F2844",
          card: "#143052",
          elevated: "#1A3A5C",
        },
        gold: {
          DEFAULT: "#C9A227",
          light: "#F0D060",
          dim: "#9A7B1A",
          muted: "#C9A22733",
        },
        brand: {
          DEFAULT: "#0176D3",
          dark: "#032D60",
          light: "#4DA3FF",
        },
        accent: {
          cyan: "#22D3EE",
          violet: "#A78BFA",
          emerald: "#34D399",
        },
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
        display: ["Plus Jakarta Sans", "Inter", "system-ui", "sans-serif"],
        hud: ["JetBrains Mono", "ui-monospace", "monospace"],
        orbit: ["Orbitron", "JetBrains Mono", "monospace"],
      },
      fontSize: {
        "2xs": ["0.625rem", { lineHeight: "0.875rem" }],
      },
      boxShadow: {
        "hud-glow":
          "0 0 0 1px rgba(34,211,238,0.1) inset, 0 0 24px rgba(34,211,238,0.08), 0 8px 32px rgba(0,0,0,0.5)",
        card: "0 1px 0 0 rgba(255,255,255,0.06) inset, 0 8px 32px rgba(0,0,0,0.4)",
        "card-hover":
          "0 1px 0 0 rgba(201,162,39,0.15) inset, 0 20px 60px rgba(0,0,0,0.5), 0 0 40px rgba(201,162,39,0.06)",
        glow: "0 0 0 1px rgba(201,162,39,0.25), 0 8px 40px rgba(201,162,39,0.12)",
        "glow-blue": "0 0 40px rgba(1,118,211,0.15)",
        nav: "0 1px 0 rgba(255,255,255,0.06)",
      },
      backgroundImage: {
        "mesh-hero":
          "radial-gradient(ellipse 80% 60% at 70% -10%, rgba(1,118,211,0.22), transparent), radial-gradient(ellipse 50% 40% at 10% 100%, rgba(201,162,39,0.14), transparent), radial-gradient(ellipse 40% 30% at 90% 80%, rgba(167,139,250,0.08), transparent)",
        "grid-subtle":
          "linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px)",
        "gradient-gold": "linear-gradient(135deg, #C9A227 0%, #F0D060 50%, #C9A227 100%)",
        "gradient-text": "linear-gradient(135deg, #FFFFFF 0%, #E4C04A 60%, #4DA3FF 100%)",
      },
      backgroundSize: {
        grid: "40px 40px",
      },
      animation: {
        "pulse-soft": "pulse-soft 2s ease-in-out infinite",
        float: "float 8s ease-in-out infinite",
        "float-delayed": "float 8s ease-in-out 3s infinite",
        shimmer: "shimmer 3s linear infinite",
        "spin-slow": "spin 20s linear infinite",
        "ping-slow": "ping 3s cubic-bezier(0,0,0.2,1) infinite",
        "gradient-x": "gradient-x 6s ease infinite",
        "fade-up": "fade-up 0.4s ease-out forwards",
      },
      keyframes: {
        "pulse-soft": {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.55" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0) scale(1)" },
          "50%": { transform: "translateY(-20px) scale(1.03)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% center" },
          "100%": { backgroundPosition: "200% center" },
        },
        "gradient-x": {
          "0%, 100%": { backgroundPosition: "0% 50%" },
          "50%": { backgroundPosition: "100% 50%" },
        },
        "fade-up": {
          from: { opacity: "0", transform: "translateY(16px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
      },
    },
  },
  plugins: [],
};
