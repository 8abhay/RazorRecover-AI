import React from "react";
import { Loader2 } from "lucide-react";
import { twMerge } from "tailwind-merge";

interface LoadingSpinnerProps {
  size?: "sm" | "md" | "lg";
  message?: string;
  className?: string;
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  size = "md",
  message,
  className,
}) => {
  const sizeStyles = {
    sm: "w-4 h-4",
    md: "w-6 h-6",
    lg: "w-8 h-8",
  };

  return (
    <div className={twMerge("flex flex-col items-center justify-center gap-3 p-4", className)}>
      <Loader2
        className={twMerge("animate-spin text-blue-500", sizeStyles[size])}
      />
      {message && (
        <span className="text-xs font-medium text-slate-400">{message}</span>
      )}
    </div>
  );
};
