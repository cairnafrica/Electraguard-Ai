"use client";

import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from "react";
import type { StaffNavItem } from "../../../../ui";
import { useStaffT } from "../_lib/staffText";
import styles from "./StaffCommandPalette.module.css";

export type StaffCommandPaletteProps = {
  items: StaffNavItem[];
  onNavigate: (href: string) => void;
};

type PaletteEntry = {
  id: string;
  label: string;
  group?: string;
  href: string;
};

const CASE_REF_RE = /^EG-[A-Z0-9-]+$/i;

/**
 * Staff-only command palette opened with Ctrl+K / Cmd+K or "/" (outside text inputs).
 * Uses native modal <dialog> for inert background, Escape close, and focus return.
 */
export function StaffCommandPalette({ items, onNavigate }: StaffCommandPaletteProps) {
  const ts = useStaffT();
  const titleId = useId();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const openerRef = useRef<HTMLElement | null>(null);

  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);

  const entries = useMemo<PaletteEntry[]>(() => {
    const q = query.trim();
    const ql = q.toLowerCase();
    const list: PaletteEntry[] = items
      .filter((item) => !ql || item.label.toLowerCase().includes(ql) || (item.group ?? "").toLowerCase().includes(ql))
      .map((item) => ({
        id: item.href,
        label: item.label,
        group: item.group,
        href: item.href,
      }));
    if (CASE_REF_RE.test(q)) {
      const ref = q.toUpperCase();
      list.unshift({
        id: `case-${ref}`,
        label: ts("s00.cmd.goToCase", { ref }),
        href: `/s/cases/${encodeURIComponent(ref)}`,
      });
    }
    return list;
  }, [items, query, ts]);

  useEffect(() => {
    const onGlobalKey = (event: globalThis.KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const inEditable =
        !!target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable);

      const isModK = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k";
      const isSlash = !event.ctrlKey && !event.metaKey && !event.altKey && event.key === "/" && !inEditable;
      if (!isModK && !isSlash) return;

      event.preventDefault();
      openerRef.current = document.activeElement as HTMLElement | null;
      setQuery("");
      setActive(0);
      setOpen(true);
    };
    window.addEventListener("keydown", onGlobalKey);
    return () => window.removeEventListener("keydown", onGlobalKey);
  }, []);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open) {
      if (!dialog.open) dialog.showModal();
      const prevOverflow = document.body.style.overflow;
      document.body.style.overflow = "hidden";
      requestAnimationFrame(() => inputRef.current?.focus());
      return () => {
        document.body.style.overflow = prevOverflow;
      };
    } else if (dialog.open) {
      dialog.close();
      openerRef.current?.focus?.();
    }
  }, [open]);

  const close = () => setOpen(false);

  const choose = (entry: PaletteEntry | undefined) => {
    if (!entry) return;
    setOpen(false);
    onNavigate(entry.href);
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLDialogElement>) => {
    if (event.key === "ArrowDown" && entries.length > 0) {
      event.preventDefault();
      setActive((i) => (i + 1) % entries.length);
    } else if (event.key === "ArrowUp" && entries.length > 0) {
      event.preventDefault();
      setActive((i) => (i - 1 + entries.length) % entries.length);
    } else if (event.key === "Enter" && entries.length > 0) {
      event.preventDefault();
      choose(entries[Math.min(active, entries.length - 1)]);
    }
  };

  return (
    <dialog
      ref={dialogRef}
      className={styles.dialog}
      aria-labelledby={titleId}
      aria-modal="true"
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === dialogRef.current) close();
      }}
      onKeyDown={handleKeyDown}
      data-testid="staff-command-palette"
    >
      <h2 id={titleId} className="sr-only">
        {ts("s00.cmd.heading")}
      </h2>
      <div className={styles.head}>
        <input
          ref={inputRef}
          type="search"
          className={styles.input}
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setActive(0);
          }}
          placeholder={ts("s00.cmd.placeholder")}
          aria-label={ts("s00.cmd.placeholder")}
          data-testid="staff-command-input"
        />
        <span className={styles.hint} aria-hidden="true">
          Esc
        </span>
      </div>
      {entries.length === 0 ? (
        <p className={styles.empty}>{ts("s00.cmd.empty")}</p>
      ) : (
        <ul className={styles.list} role="listbox" aria-label={ts("s00.cmd.heading")}>
          {entries.map((entry, index) => (
            <li key={entry.id}>
              <button
                type="button"
                role="option"
                aria-selected={index === active}
                className={styles.itemBtn}
                onClick={() => choose(entry)}
                data-testid={`staff-cmd-item-${index}`}
              >
                <span>{entry.label}</span>
                {entry.group ? <span className={styles.group}>{entry.group}</span> : null}
              </button>
            </li>
          ))}
        </ul>
      )}
    </dialog>
  );
}
