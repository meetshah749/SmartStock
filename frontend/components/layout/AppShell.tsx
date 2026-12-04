"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { X } from "lucide-react";
import Link from "next/link";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";
import { Footer } from "./Footer";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [navigationOpen, setNavigationOpen] = useState(false);
  const drawerRef = useRef<HTMLDialogElement>(null);
  const pathname = usePathname();
  const publicPage = ["/login", "/register", "/forgot-password", "/reset-password", "/verify-email"].includes(pathname);
  useEffect(() => {
    const dialog = drawerRef.current;
    if (navigationOpen) dialog?.showModal();
    else dialog?.close();
    const originalOverflow = document.body.style.overflow;
    if (navigationOpen) document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = originalOverflow;
    };
  }, [navigationOpen]);
  useEffect(() => {
    drawerRef.current?.close();
  }, [pathname]);
  if (publicPage) return <div className="flex min-h-screen flex-col">
    <header className="flex h-[72px] items-center justify-between px-5 sm:px-10">
      <Link href="/" className="text-[19px] font-semibold tracking-tight">SmartStock <span className="text-xs font-normal tracking-normal text-txt-muted">AI</span></Link>
      <div className="flex items-center gap-3"><Link href="/stocks" className="text-sm text-txt-secondary hover:text-brand-bright">Explore markets</Link><ThemeToggle /></div>
    </header>
    <main id="main-content" tabIndex={-1} className="flex min-w-0 flex-1 items-center justify-center px-4 py-6 sm:py-10">{children}</main>
    <Footer />
  </div>;
  return (
    <div className="min-h-screen lg:pl-[224px]">
      <aside className="fixed inset-y-0 left-0 hidden w-[224px] border-r border-border lg:block">
        <Sidebar />
      </aside>
      <dialog
        ref={drawerRef}
        aria-label="Navigation"
        onClose={() => setNavigationOpen(false)}
        onClick={(event) => {
          if (event.target === event.currentTarget) setNavigationOpen(false);
        }}
        className="navigation-drawer"
      >
        <button
          autoFocus
          aria-label="Close navigation"
          onClick={() => setNavigationOpen(false)}
          className="icon-button absolute right-3 top-4 z-10 h-9 w-9 border-border bg-surface-card text-txt-primary"
        >
          <X className="h-4 w-4" />
        </button>
        <Sidebar onNavigate={() => setNavigationOpen(false)} />
      </dialog>
      <div className="flex min-h-screen min-w-0 flex-col">
        <Header
          key={pathname}
          onOpenNavigation={() => setNavigationOpen(true)}
        />
        <main
          id="main-content"
          tabIndex={-1}
          className="mx-auto w-full max-w-[1440px] min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8"
        >
          {children}
        </main>
        <Footer />
      </div>
    </div>
  );
}
