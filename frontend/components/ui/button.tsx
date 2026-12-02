import type { ComponentProps } from "react";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function Button({ className, ...props }: ComponentProps<"button">) {
  return <button data-slot="button" className={twMerge(clsx("button", className))} {...props} />;
}
