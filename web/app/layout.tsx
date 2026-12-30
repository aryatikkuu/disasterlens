import type { Metadata, Viewport } from "next";
import { Archivo, Noto_Sans_Sinhala, Noto_Sans_Tamil } from "next/font/google";
import "./globals.css";

// One bold family for each script. A phone downloads only the ones it shows.
const latin = Archivo({ subsets: ["latin"], variable: "--latin" });
const sinhala = Noto_Sans_Sinhala({ subsets: ["sinhala"], variable: "--sinhala", preload: false, adjustFontFallback: false });
const tamil = Noto_Sans_Tamil({ subsets: ["tamil"], variable: "--tamil", preload: false, adjustFontFallback: false });

export const metadata: Metadata = {
  title: "DisasterLens",
  icons: "/icon.svg",
  description: "Flood warnings for your area in Sinhala, Tamil and English.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${latin.variable} ${sinhala.variable} ${tamil.variable}`}>
      <body>{children}</body>
    </html>
  );
}
