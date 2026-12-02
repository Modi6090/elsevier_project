import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "ResearchIQ", description: "A private workspace for scientific literature." };

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
