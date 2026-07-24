import type { Metadata } from "next";

import { SiteHeader } from "@/components/SiteHeader";
import { ThemeProvider, themeInitScript } from "@/lib/theme";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "myNote — Video to premium notes",
    template: "%s · myNote",
  },
  description:
    "Turn videos into premium, human-quality notes. Structured, faithful, never a raw transcript dump.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="min-h-screen">
        <ThemeProvider>
          <SiteHeader />
          <main className="mx-auto w-full max-w-3xl px-5 pb-24 pt-10 sm:pt-16">{children}</main>
        </ThemeProvider>
      </body>
    </html>
  );
}
