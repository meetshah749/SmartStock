"use client";

import { ReactNode, useId, useRef, useState, useSyncExternalStore } from "react";

export function PageHeader({ title, description, action, eyebrow }: {
  title: string; description?: string; action?: ReactNode; eyebrow?: string;
}) {
  return <header className="flex flex-wrap items-end justify-between gap-4">
    <div className="min-w-0">{eyebrow && <p className="eyebrow mb-2">{eyebrow}</p>}<h1 className="page-heading">{title}</h1>{description && <p className="page-description">{description}</p>}</div>
    {action && <div className="flex flex-wrap items-center gap-2">{action}</div>}
  </header>;
}

export function WorkspaceTabs({ label, items, defaultTab }: {
  label: string;
  items: { id: string; label: string; content: ReactNode }[];
  defaultTab?: string;
}) {
  const [active, setActive] = useState(defaultTab || items[0]?.id);
  const prefix = useId();
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  return <div className="min-w-0 space-y-6">
    <div role="tablist" aria-label={label} className="workspace-tabs">
      {items.map((item, index) => <button
        type="button" key={item.id} ref={element => { buttons.current[index] = element; }}
        role="tab" id={`${prefix}-${item.id}-tab`} aria-selected={active === item.id}
        aria-controls={`${prefix}-${item.id}-panel`} tabIndex={active === item.id ? 0 : -1}
        className="workspace-tab" onClick={() => setActive(item.id)}
        onKeyDown={event => {
          const next = event.key === "ArrowRight" ? (index + 1) % items.length
            : event.key === "ArrowLeft" ? (index - 1 + items.length) % items.length
              : event.key === "Home" ? 0 : event.key === "End" ? items.length - 1 : null;
          if (next !== null) { event.preventDefault(); setActive(items[next].id); buttons.current[next]?.focus(); }
        }}
      >{item.label}</button>)}
    </div>
    {items.map(item => <div key={item.id} id={`${prefix}-${item.id}-panel`} role="tabpanel"
      aria-labelledby={`${prefix}-${item.id}-tab`} hidden={active !== item.id} tabIndex={0} className="min-w-0 outline-offset-4">
      {item.content}
    </div>)}
  </div>;
}

export function InlineDisclosure({ title, children, description }: {
  title: string; children: ReactNode; description?: string;
}) {
  return <details className="workspace-panel group p-4 sm:p-5">
    <summary className="cursor-pointer text-sm font-medium text-txt-primary">{title}{description && <span className="mt-1 block pr-5 text-xs font-normal text-txt-muted">{description}</span>}</summary>
    <div className="mt-5 border-t border-border pt-5">{children}</div>
  </details>;
}

const subscribeCompact = (listener: () => void) => {
  const query = window.matchMedia("(max-width: 767px)");
  query.addEventListener("change", listener);
  return () => query.removeEventListener("change", listener);
};
export function ResponsiveDisclosure({ title, description, children }: {
  title: string; description: string; children: ReactNode;
}) {
  const compact = useSyncExternalStore(subscribeCompact, () => window.matchMedia("(max-width: 767px)").matches, () => false);
  return <details open={!compact} className="responsive-disclosure min-w-0">
    <summary className="workspace-panel cursor-pointer p-4 text-base font-medium md:hidden">{title}<span className="mt-1 block text-xs font-normal text-txt-muted">{description}</span></summary>
    <div className="mt-3 md:mt-0">{children}</div>
  </details>;
}
