import type { HTMLAttributes } from "react";
export function Badge({ children, className = "" }: HTMLAttributes<HTMLSpanElement>) { return <span className={`badge ${className}`}>{children}</span>; }
