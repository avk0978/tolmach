"use client";
import { useState, useCallback } from "react";
import { useLang } from "@/lib/lang-context";

declare global {
  interface Window {
    Wayforpay: new () => {
      run: (
        options: Record<string, unknown>,
        callback: (e: { data: string }) => void
      ) => void;
    };
  }
}

export interface WfpData {
  merchantAccount: string;
  merchantDomainName: string;
  orderReference: string;
  orderDate: number;
  amount: string;
  currency: string;
  productName: string[];
  productCount: string[];
  productPrice: string[];
  merchantSignature: string;
  returnUrl: string;
  serviceUrl: string;
  language: string;
  defaultPaymentSystem: string;
}

interface PaymentFormProps {
  data: WfpData;
  onApproved: () => void;
}

function loadWfpScript(): Promise<void> {
  return new Promise((resolve) => {
    if (typeof window.Wayforpay !== "undefined") { resolve(); return; }
    const script = document.createElement("script");
    script.src = "https://secure.wayforpay.com/server/pay-widget.js";
    script.onload = () => resolve();
    document.head.appendChild(script);
  });
}

export default function PaymentForm({ data, onApproved }: PaymentFormProps) {
  const { t } = useLang();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handlePay = useCallback(async () => {
    setLoading(true);
    setError("");
    await loadWfpScript();
    const payment = new window.Wayforpay();
    payment.run(data as unknown as Record<string, unknown>, (e) => {
      if (e.data === "WfpWidgetEventApproved") {
        onApproved();
      } else if (e.data === "WfpWidgetEventDeclined") {
        setError(t.pay_declined);
      }
      setLoading(false);
    });
  }, [data, onApproved, t.pay_declined]);

  return (
    <div className="space-y-3">
      {error && <p className="text-red-500 text-sm">{error}</p>}
      <button
        onClick={handlePay}
        disabled={loading}
        className="w-full bg-green-600 hover:bg-green-700 disabled:bg-gray-300 text-white font-semibold py-3 rounded-xl transition-colors"
      >
        {loading ? t.pay_loading_wfp : t.pay_btn}
      </button>
    </div>
  );
}
