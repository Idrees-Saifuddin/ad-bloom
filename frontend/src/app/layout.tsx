import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Ad Bloom — AI Ad Studio",
  description: "Turn raw product photos into polished, platform-ready ads in seconds.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
