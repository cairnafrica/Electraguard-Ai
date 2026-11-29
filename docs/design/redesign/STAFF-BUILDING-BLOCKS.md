# Staff console: shadcn/ui building blocks

**Status:** READY · 28 Nov 2026 · Screens: the staff desk only (`app/(staff)/s/**`, S-01 to S-11). Binding: [design-contract.md](../design-contract.md), [DESIGN-SPEC.md](DESIGN-SPEC.md) "Staff desk" and §B0 token names. Do not change any screen's behaviour, wording or API calls; this is about the parts under them.

## 1. Why

The staff desk is built from our own hand-made parts: `ui/Sheet` (used for every confirm), `ui/StaffShell/Popover`, the tab row hand-written in `OpsView.tsx`, `ui/DataTable`, and a `/` key that only jumps to the search box. They work. What they lack is the long tail that well-tested primitives get right: focus return after nested layers, scroll lock, collision-aware placement, typeahead in menus, consistent Escape handling across layers. The desk also misses three things coordinators use all day: a command palette, row action menus and tooltips on icon buttons. shadcn/ui is the best-known way to assemble these, so we take its building blocks.

## 2. What we take from shadcn/ui, and what we do not

shadcn/ui is not a package; it is copy-in components built on **Radix UI primitives**, **cmdk** and **Sonner**, styled with **Tailwind**. This app styles everything with CSS modules and `frontend/ui/tokens.css`.

| Part | Decision | Reason |
|---|---|---|
| Radix UI primitives (MIT): `@radix-ui/react-alert-dialog`, `-dialog`, `-dropdown-menu`, `-popover`, `-tooltip`, `-tabs` | **Use** | The behaviour layer of shadcn/ui: accessible, unstyled, installed one by one. |
| cmdk (MIT) | **Use** | shadcn's Command component. Powers the command palette (4.5). |
| shadcn/ui component structure and naming | **Use as the pattern** | Each block is a small wrapper file with the same parts shadcn uses (`Dialog`, `DialogContent`, `DialogTitle` …), so anyone who knows shadcn can read it. |
| Tailwind and shadcn's class strings | **No** | A second styling system next to our tokens would split the design in two and add a build step. Each wrapper is styled with a CSS module using our tokens. |
| Sonner (MIT) toasts | **No for now** | The staff desk shows results inline next to the action, which is clearer for audit work. Revisit only if a screen needs a toast. |
| TanStack Table (MIT) | **Later, optional** (phase 3) | Only if the review queue gets bulk selection. `ui/DataTable` already sorts and has `aria-sort`. |

## 3. Hard boundary: staff only

- New files live in **`frontend/app/(staff)/s/_ui/`**, not in the shared `frontend/ui/`. `ui/Sheet` is also used by 24 observer, citizen and public files; **it is not changed**.
- Observer, citizen and public routes must not import anything from `_ui` or any Radix or cmdk package. The observer first-load budget (≤ 300 KB, design contract rule 10) must be byte-identical before and after.
- Phone use of the staff desk (read-only) must keep working at 360 px.

## 4. The blocks and where each replaces something

### 4.1 `AlertDialog`: every destructive confirm
Replaces the `Sheet` used as a confirm in `AdminCodesView` (print, revoke, reissue, reset PIN), `AdminStaffView` (reset 2FA, offboard), `AdminSettingsView` (pause intake), `PublishView` (approve, discard), `DiscussionModView`, `RumourView`, `SecurityView`, `CaseView`. Same title, text, reason field, button order (Cancel first, then the danger button) and test ids. Focus starts on Cancel, Escape cancels, focus returns to the button that opened it.

### 4.2 `Dialog`: non-destructive panels
The shortcuts list (`staff-shortcuts` in `StaffShell`) and any other `Sheet` in staff views that is not a confirm.

### 4.3 `DropdownMenu`: the user menu and row actions
- The top bar's user menu (`StaffShell`): sign out, theme, shortcuts.
- A "More" menu at the end of rows that today show two or more action buttons (code list in S-09, staff list in S-10). Arrow keys, typeahead, Escape.

### 4.4 `Popover`, `Tooltip`, `Tabs`
- `Popover` replaces `ui/StaffShell/Popover.tsx` (same props via a thin adapter, so callers do not change).
- `Tooltip` on every icon-only button in the staff desk (copy reference, open, refresh). Text comes from the button's existing `aria-label`; delay 500 ms; never on touch.
- `Tabs` replaces the hand-written tab row and arrow-key code in `OpsView.tsx` (and any other staff tab row), keeping the URL behaviour if there is one.

### 4.5 `CommandPalette` (cmdk)
`/` or Ctrl+K opens it (today `/` only focuses search; keep that working when focus is already in a text field).
- **Go to:** every staff section the person's role can see (from the same list `StaffShell` uses for the rail).
- **Find a report:** typing something shaped like a report reference opens that case; the existing reference search is the only lookup, no new API.
- **Actions:** only page-level actions that exist today (for example "Refresh operations room"). No destructive action is ever run from the palette.
- Every label is a message key in all five languages. Lists the shortcut next to each item.

## 5. Look
Each wrapper uses our tokens only: `--paper-raised` surfaces, `--rule` borders, `--radius` corners, `--ink`/`--ink-2` text, `--danger` for the destructive button, focus ring as in the rest of the app. Overlays use `--dur-sheet` in and `--dur-exit` out with `--ease-enter`/`--ease-exit`, instant under reduced motion. Staff type stays one step smaller (DESIGN-SPEC "Staff desk"). Light and dark both.

## 6. Order (each phase is one pull request)
1. `_ui` wrappers + `AlertDialog` replacing every staff confirm (largest gain: consistent, safe confirms).
2. `DropdownMenu`, `Popover` adapter, `Tooltip`, `Tabs`, `Dialog` for shortcuts.
3. `CommandPalette`. Then, only if time allows before 13 Dec, TanStack Table for the queue.

## 7. Done when (each one checked and shown)
1. All existing staff end-to-end tests pass with **no test id or text changes**.
2. Route size report: `/o`, `/r/*` and `/` identical before and after; staff route growth stated per phase (target ≤ 35 KB gzip in total for phases 1–3).
3. Keyboard-only walk-through recorded for S-09 revoke, S-10 offboard, S-07 approve and the palette: open, act or cancel, focus returns to the opener.
4. axe on every staff screen: no new violations; screen reader announces dialog title and description.
5. Screenshots of each changed screen at 1280 × 800 and 360 × 800, light and dark, compared with `docs/design/staff-screens-shots/`; visible differences only where this plan asks for them (tooltips, menus, palette).
6. `grep` proves no file outside `app/(staff)` imports `_ui`, `@radix-ui/*` or `cmdk`.
