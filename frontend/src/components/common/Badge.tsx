import React from "react";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export type BadgeVariant =
  | "success"
  | "warning"
  | "danger"
  | "info"
  | "neutral"
  | "purple";

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
  size?: "sm" | "md";
  dot?: boolean;
}

export const Badge: React.FC<BadgeProps> = ({
  variant = "neutral",
  size = "md",
  dot = true,
  children,
  className,
  ...props
}) => {
  const variantStyles: Record<BadgeVariant, { bg: string; dot: string; text: string }> = {
    success: {
      bg: "bg-emerald-950/60 border-emerald-800/60 text-emerald-300",
      dot: "bg-emerald-400",
      text: "text-emerald-300",
    },
    warning: {
      bg: "bg-amber-950/60 border-amber-800/60 text-amber-300",
      dot: "bg-amber-400",
      text: "text-amber-300",
    },
    danger: {
      bg: "bg-rose-950/60 border-rose-800/60 text-rose-300",
      dot: "bg-rose-400",
      text: "text-rose-300",
    },
    info: {
      bg: "bg-sky-950/60 border-sky-800/60 text-sky-300",
      dot: "bg-sky-400",
      text: "text-sky-300",
    },
    purple: {
      bg: "bg-purple-950/60 border-purple-800/60 text-purple-300",
      dot: "bg-purple-400",
      text: "text-purple-300",
    },
    neutral: {
      bg: "bg-slate-800/70 border-slate-700/60 text-slate-300",
      dot: "bg-slate-400",
      text: "text-slate-300",
    },
  };

  const sizeStyles = {
    sm: "px-2 py-0.5 text-[11px]",
    md: "px-2.5 py-1 text-xs",
  };

  const style = variantStyles[variant];

  return (
    <span
      className={twMerge(
        "inline-flex items-center gap-1.5 font-medium border rounded-full font-mono transition-colors",
        style.bg,
        sizeStyles[size],
        className
      )}
      {...props}
    >
      {dot && (
        <span className={clsx("w-1.5 h-1.5 rounded-full flex-shrink-0", style.dot)} />
      )}
      <span>{children}</span>
    </span>
  );
};
