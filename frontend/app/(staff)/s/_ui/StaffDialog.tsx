"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { Sheet, type SheetProps } from "../../../../ui";

export type StaffDialogProps = SheetProps & {
  /** Use "alertdialog" for destructive confirmations so screen readers announce urgency. */
  role?: "dialog" | "alertdialog";
  /** For alertdialogs, focus the first secondary/quiet button on open instead of the destructive action. */
  initialFocus?: "auto" | "cancel";
};

/**
 * Staff-only accessible modal dialog wrapper over Sheet with body scroll lock
 * and optional Cancel-first focus for destructive confirmations.
 */
export function StaffDialog({
  open,
  role = "dialog",
  initialFocus = role === "alertdialog" ? "cancel" : "auto",
  children,
  ...rest
}: StaffDialogProps): ReactNode {
  const openerRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement as HTMLElement | null;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    if (initialFocus === "cancel") {
      requestAnimationFrame(() => {
        const dialog = document.querySelector<HTMLDialogElement>("dialog[open]");
        const cancelBtn = dialog?.querySelector<HTMLButtonElement>("footer button");
        cancelBtn?.focus();
      });
    }

    return () => {
      document.body.style.overflow = prevOverflow;
      openerRef.current?.focus?.();
    };
  }, [open, initialFocus]);

  return (
    <Sheet open={open} {...rest}>
      {children}
    </Sheet>
  );
}
