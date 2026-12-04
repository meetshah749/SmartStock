"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { X } from "lucide-react";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";
import { Footer } from "./Footer";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [navigationOpen, setNavigationOpen] = useState(false);
  const drawerRef = useRef<HTMLDialogElement>(null);
  const pathname = usePathname();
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
  return (
    <div className="min-h-screen lg:pl-[232px]">
      <aside className="fixed inset-y-0 left-0 hidden w-[232px] border-r border-border lg:block">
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
          className="icon-button absolute right-3 top-3 border-white/20 text-[#eaf2ed] hover:bg-white/10"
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
          className="mx-auto w-full max-w-[1600px] min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-9 lg:py-8"
        >
          {children}
        </main>
        <Footer />
      </div>
    </div>
  );
}
