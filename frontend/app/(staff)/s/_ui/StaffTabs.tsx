"use client";

import { useRef, type KeyboardEvent, type ReactNode } from "react";
import styles from "./StaffTabs.module.css";

export type StaffTabItem<T extends string> = {
  value: T;
  label: ReactNode;
  badge?: ReactNode;
  testId?: string;
};

export type StaffTabsProps<T extends string> = {
  items: Array<StaffTabItem<T>>;
  value: T;
  onChange: (value: T) => void;
  ariaLabel: string;
  panelId: string;
  idPrefix: string;
  className?: string;
  tabClassName?: string;
};

/**
 * Accessible staff tablist with roving tabindex and ArrowLeft/ArrowRight/Home/End navigation.
 */
export function StaffTabs<T extends string>({
  items,
  value,
  onChange,
  ariaLabel,
  panelId,
  idPrefix,
  className,
  tabClassName,
}: StaffTabsProps<T>) {
  const refs = useRef<Array<HTMLButtonElement | null>>([]);

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>, from: number) => {
    let next = -1;
    if (event.key === "ArrowRight") next = (from + 1) % items.length;
    else if (event.key === "ArrowLeft") next = (from - 1 + items.length) % items.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = items.length - 1;
    if (next < 0) return;
    event.preventDefault();
    const target = items[next];
    onChange(target.value);
    refs.current[next]?.focus();
  };

  return (
    <div role="tablist" aria-label={ariaLabel} className={className ?? styles.list}>
      {items.map((item, index) => {
        const selected = item.value === value;
        return (
          <button
            key={item.value}
            ref={(el) => {
              refs.current[index] = el;
            }}
            id={`${idPrefix}-${item.value}`}
            type="button"
            role="tab"
            aria-selected={selected}
            aria-controls={panelId}
            tabIndex={selected ? 0 : -1}
            className={tabClassName ?? styles.tab}
            onClick={() => onChange(item.value)}
            onKeyDown={(e) => handleKeyDown(e, index)}
            data-testid={item.testId}
          >
            {item.label}
            {item.badge}
          </button>
        );
      })}
    </div>
  );
}
