import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#07090E",
        surface: "#0D111A",
        surfaceHover: "#131926",
        borderSubtle: "rgba(255,255,255,0.08)",
        accentBlue: "#3B82F6",
        accentViolet: "#8B5CF6",
        accentEmerald: "#10B981",
        accentAmber: "#F59E0B",
        accentRose: "#F43F5E",
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
