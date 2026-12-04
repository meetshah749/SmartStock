"use client";

import React, { useEffect, useId, useRef, useState } from "react";
import { X, Wallet, ShieldCheck, AlertCircle, CheckCircle2, ArrowRight } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { API_BASE_URL } from "@/lib/api-config";
import { researchRequest } from "@/lib/research-api";

interface TradeModalProps {
  symbol: string;
  companyName: string;
  price: number;
  currency: string;
  orderType: "buy" | "sell";
  onClose: () => void;
  onSuccess: () => void;
}

export function TradeModal({
  symbol,
  companyName,
  price,
  currency,
  orderType,
  onClose,
  onSuccess,
}: TradeModalProps) {
  const { user, accessToken, refreshSession } = useAuth();
  const [quantity, setQuantity] = useState(1);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fees, setFees] = useState<{ flat_paise: number; basis_points: number } | null>(null);
  const [availableCash, setAvailableCash] = useState<number | null>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const intentRef = useRef<{ fingerprint: string; key: string } | null>(null);
  const quantityId = useId();
  useEffect(() => {
    const dialog = dialogRef.current;
    const trigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    dialog?.showModal();
    return () => {
      dialog?.close();
      document.body.style.overflow = originalOverflow;
      requestAnimationFrame(() => { if (trigger?.isConnected) trigger.focus(); });
    };
  }, []);

  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    Promise.all([
      researchRequest<{ flat_paise: number; basis_points: number }>("/orders/fees", accessToken, "GET", undefined, controller.signal),
      researchRequest<{ available_paise: number }>("/wallet/balance", accessToken, "GET", undefined, controller.signal),
    ]).then(([schedule, wallet]) => {
      if (!controller.signal.aborted) { setFees(schedule); setAvailableCash(wallet.available_paise); }
    }).catch(() => { if (!controller.signal.aborted) setError("Charges or available cash could not be loaded. Close and reopen this order to retry."); });
    return () => controller.abort();
  }, [accessToken]);

  const execPricePaise = Math.round(price * 100);
  const totalAmountRupees = price * quantity;
  const totalAmountPaise = execPricePaise * quantity;

  const estimatedFee = fees ? fees.flat_paise + Math.floor((totalAmountPaise * fees.basis_points + 5000) / 10000) : null;
  const availablePaise = availableCash;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!accessToken) {
      setError("Please log in to execute virtual trades");
      return;
    }

    setSubmitting(true);

    try {
      const fingerprint = `${user?.id}:${orderType}:${symbol}:${quantity}`;
      if (intentRef.current?.fingerprint !== fingerprint) {
        const storedKey = sessionStorage.getItem(`smartstock_pending_order:${fingerprint}`);
        intentRef.current = { fingerprint, key: storedKey || crypto.randomUUID() };
        sessionStorage.setItem(`smartstock_pending_order:${fingerprint}`, intentRef.current.key);
      }
      const endpoint = `${API_BASE_URL}/api/v1/orders/${orderType}`;
      const res = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
          "Idempotency-Key": intentRef.current.key,
        },
        body: JSON.stringify({ symbol, quantity }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Trade execution failed");
      }

      sessionStorage.removeItem(`smartstock_pending_order:${fingerprint}`);
      // An executed order must not be presented as failed if balance refresh fails.
      await refreshSession().catch(() => {});
      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.message || "Failed to execute order");
      setSubmitting(false);
    }
  };

  return (
    <dialog ref={dialogRef} aria-label={`Virtual ${orderType} order for ${symbol}`} onCancel={event => { event.preventDefault(); onClose(); }} className="m-auto w-[calc(100%-2rem)] max-w-md max-h-[90dvh] overflow-y-auto rounded-md border-0 bg-transparent p-0 text-txt-primary backdrop:bg-black/60">
      <div className="w-full max-w-md p-6 rounded-2xl bg-surface-card border border-border shadow-2xl space-y-4 relative overflow-hidden">
        
        {/* Modal Header */}
        <div className="flex items-center justify-between border-b border-border/50 pb-3">
          <div className="flex items-center gap-2">
            <span
              className={`text-sm font-extrabold uppercase px-2.5 py-0.5 rounded ${
                orderType === "buy"
                  ? "bg-financial-profit/20 text-financial-profit"
                  : "bg-financial-loss/20 text-financial-loss"
              }`}
            >
              VIRTUAL {orderType.toUpperCase()}
            </span>
            <span className="text-sm font-extrabold text-txt-primary">{symbol}</span>
          </div>

          <button onClick={onClose} aria-label="Close order" className="icon-button">
            <X className="w-5 h-5" />
          </button>
        </div>

        {error && (
          <div role="alert" className="p-3 rounded-lg bg-financial-loss/10 border border-financial-loss/30 text-financial-loss text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Demo Balance Bar */}
        <div className="p-3 rounded-xl bg-surface-elevated border border-border flex items-center justify-between text-xs font-numeric">
          <div className="flex items-center gap-2 text-txt-muted">
            <Wallet className="w-4 h-4 text-financial-profit" />
            <span>Available Balance:</span>
          </div>
          <span className="font-bold text-financial-profit">
            {availablePaise == null ? "Loading..." : `₹${(availablePaise / 100).toFixed(2)}`}
          </span>
        </div>

        {/* Order Details Form */}
        <form onSubmit={handleSubmit} className="space-y-4 font-numeric">
          <div className="space-y-1">
            <span className="text-xs text-txt-muted font-medium">{companyName}</span>
            <div className="flex justify-between items-baseline text-xs text-txt-secondary">
              <span>Market Price:</span>
              <span className="font-bold text-txt-primary">
                {currency === "INR" ? "₹" : "$"}{price.toFixed(2)}
              </span>
            </div>
          </div>

          <div>
            <label htmlFor={quantityId} className="block text-xs font-semibold text-txt-secondary mb-1">Quantity of Shares</label>
            <input
              id={quantityId}
              type="number"
              min={1}
              max={1000}
              required
              disabled={submitting}
              value={quantity}
              onChange={(e) => setQuantity(Math.max(1, parseInt(e.target.value) || 1))}
              className="w-full px-3.5 py-2.5 rounded-lg bg-surface-main border border-border text-txt-primary font-bold text-sm focus:outline-none focus:border-brand-primary"
            />
          </div>

          <div className="p-3.5 rounded-xl bg-surface-main border border-border/80 space-y-1.5 text-xs">
            <div className="flex justify-between text-txt-secondary">
              <span>Estimated Order Value:</span>
              <span className="font-bold text-txt-primary">
                {currency === "INR" ? "₹" : "$"}{totalAmountRupees.toFixed(2)}
              </span>
            </div>
            <div className="flex justify-between text-[11px] text-txt-muted font-mono">
              <span>Paise Accounting:</span>
              <span>{totalAmountPaise.toLocaleString()} Paise</span>
            </div>
            <p className="text-xs text-txt-muted">Estimated simulation charges: {estimatedFee == null ? "Loading..." : `₹${(estimatedFee / 100).toFixed(2)}`}. Final quote and charges are recorded with the fill.</p>
          </div>

          {/* Legal Compliance Banner */}
          <div className="p-3 rounded-lg bg-brand-primary/10 border border-brand-primary/20 text-[11px] text-brand-bright flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 shrink-0" />
            <span>SIMULATED VIRTUAL ORDER — NOT A REAL EXCHANGE TRADE</span>
          </div>

          <button
            type="submit"
            disabled={submitting || fees === null || availableCash === null}
            className={`w-full py-3 rounded-xl text-white font-extrabold text-sm shadow-lg flex items-center justify-center gap-2 transition-all disabled:opacity-50 ${
              orderType === "buy"
                ? "bg-financial-profit hover:bg-financial-profitLight shadow-financial-profit/25"
                : "bg-financial-loss hover:bg-financial-lossLight shadow-financial-loss/25"
            }`}
          >
            {submitting ? "Executing Order..." : `Confirm Virtual ${orderType.toUpperCase()}`}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

      </div>
    </dialog>
  );
}
