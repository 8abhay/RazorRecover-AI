import React from "react";
import { FlaskConical } from "lucide-react";
import { twMerge } from "tailwind-merge";

interface SyntheticDataNoticeProps {
  className?: string;
  message?: string;
}

export const SyntheticDataNotice: React.FC<SyntheticDataNoticeProps> = ({
  className,
  message,
}) => {
  return (
    <div
      className={twMerge(
        "flex items-start gap-2.5 text-[11px] font-mono text-amber-300 bg-amber-950/30 border border-amber-800/50 rounded-md px-3.5 py-2.5 mb-6",
        className
      )}
    >
      <FlaskConical className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" />
      <span className="leading-relaxed">
        <span className="font-semibold tracking-wide">
          SYNTHETIC / SIMULATION DATA —{" "}
        </span>
        {message ||
          "Figures below are produced by the deterministic batch recovery simulation, not live Razorpay, SMS, or WhatsApp integrations."}
      </span>
    </div>
  );
};
