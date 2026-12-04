import type { Metadata } from "next";
import "./globals.css";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import { AuthProvider } from "@/lib/auth-context";
import { AppShell } from "@/components/layout/AppShell";
import { StockAssistant } from "@/components/assistant/StockAssistant";

export const metadata: Metadata = {
  title: "SmartStock AI — Financial Intelligence & Virtual Trading Platform",
  description: "Stock research, technical analysis, historical backtesting, and simulated trading for learning.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen flex flex-col font-sans antialiased selection:bg-brand-primary selection:text-white">
        <ThemeProvider
          attribute="class"
          defaultTheme="light"
          enableSystem
          disableTransitionOnChange
        >
          <AuthProvider>
            <a href="#main-content" className="skip-link">Skip to main content</a>
            <AppShell>{children}</AppShell>
            <StockAssistant />
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
