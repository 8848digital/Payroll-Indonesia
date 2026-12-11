# Employee Custom Fields Check — Indonesia Tax/ID Fields

**Date:** 2026-12-10

## Executive Summary

Five Indonesia-specific custom fields were expected on the Employee doctype's full
form, directly after the `status` field: `ktp_no`, `npwp_no`, `tax_status`,
`tax_section`, and `id_section`. On **indo-company**, none of the five exist — they
are missing from the doctype definition itself (not a cache or quick-entry issue),
confirmed via `frappe.get_meta`, a DOM check, and direct `Custom Field` /
`Property Setter` queries that all came back empty. A repo-wide search across every
installed app found no fixture, patch, or custom-app code that defines these fields
anywhere, so there is nothing to "restore" — they would need to be created from
scratch. **ucc.site** could not be checked: its ngrok tunnel is offline
(`ERR_NGROK_3200`), so the status of these fields on that site remains unknown. No
site, database, or app code was changed during this investigation.

## Findings by Site

### Site 1: indo-company (`http://indo-company:8006`)

| Field | Label | Expected position | Present? |
|---|---|---|---|
| `id_section` | Dokumen Identitas (section break) | after `status` | No |
| `ktp_no` | Nomor KTP | after `id_section` | No |
| `tax_section` | Informasi Perpajakan (section break) | after `ktp_no` | No |
| `npwp_no` | Nomor NPWP / Tax ID | after `tax_section` | No |
| `tax_status` | Status Pajak (tax slab) | after `npwp_no` | No |

**Result: 0 of 5 present.**

### Site 2: ucc.site (`https://guidable-capitol-hug.ngrok-free.dev`)

| Field | Label | Expected position | Present? |
|---|---|---|---|
| `id_section` | Dokumen Identitas (section break) | after `status` | Unknown |
| `ktp_no` | Nomor KTP | after `id_section` | Unknown |
| `tax_section` | Informasi Perpajakan (section break) | after `ktp_no` | Unknown |
| `npwp_no` | Nomor NPWP / Tax ID | after `tax_section` | Unknown |
| `tax_status` | Status Pajak (tax slab) | after `npwp_no` | Unknown |

**Result: not checked** — tunnel offline.

## Evidence

### indo-company

- **Browser check (Chrome, 2026-12-10):** hard-reloaded the page, then opened an
  existing record (`HR-EMP-00001`, Pooja Vadher) in the **full form** — the
  "New Employee" quick-entry dialog was deliberately not used, to rule out
  quick-entry-only field filtering as the cause.
- **DOM check:** none of the five fields appear anywhere in the rendered page.
- **`frappe.get_meta("Employee")` check:** none of the five fieldnames are present
  in the returned field list. The fields immediately following `status` in field
  order are: `erpnext_user`, `user_id`, `create_user`, `create_user_permission`,
  `wajib_absen_sebelum_masuk`, `company_details_section`, `company`. No tax or ID
  section exists in that sequence.
- **`Custom Field` doctype query** (`dt = "Employee"`, filtered to the five
  fieldnames): 0 records returned.
- **`Property Setter` query** for the same fieldnames: 0 records returned — so the
  fields are not merely hidden by a property setter override; they do not exist as
  doctype-level definitions at all.
- **Control check:** other custom fields on Employee load and render normally
  (`approvers_section`, `expense_approver`, `grade`, `employment_type`,
  `default_shift`, `health_insurance_provider`, `health_insurance_no`, and others),
  confirming custom-field loading in general is not broken on this site.

### ucc.site

- Two attempts to open `/app/employee` both returned an ngrok error page:
  `ERR_NGROK_3200` — "The endpoint guidable-capitol-hug.ngrok-free.dev is offline."
- No further evidence could be collected; the site itself was not reachable.

### Repository search (read-only)

A recursive, case-sensitive search across every app under `apps/` for the
fieldnames, labels, and section titles involved (`ktp_no`, `npwp_no`,
`tax_status` + "Status Pajak", "Informasi Perpajakan", "Dokumen Identitas")
returned **no matches** in any `.json` or `.py` file — including:

- `apps/payroll_indonesia/payroll_indonesia/fixtures/custom_field.json` — defines
  only one custom field, `Salary Slip-employer_contributions` (a Table field on
  **Salary Slip**, not Employee).
- `apps/erpnext_indonesia_localization/erpnext_indonesia_localization/fixtures/custom_field.json`
  — defines 68 custom fields, none targeting `Employee` (they target `Customer
  Group`, `Country`, `Customer`, `Sales Taxes and Charges Template`, `Item`,
  `Sales Invoice Item`, `Company`, `UOM`, `Branch`, `Sales Taxes and Charges`,
  `Purchase Invoice`, `Sales Invoice`).
- No patch (`payroll_indonesia/patches.txt` and patch modules) references these
  fieldnames.

**Conclusion:** there is no existing definition for these five fields anywhere in
the current codebase. They are not "missing from the site" in the sense of a
failed install of something that exists in code — there is nothing in the repo to
install.

## Root Cause

The fields are absent from the Employee doctype definition on indo-company itself —
confirmed at the meta level, the `Custom Field` table, and the `Property Setter`
table, all independently returning no records. This rules out:

- **Stale cache / stale built assets** — ruled out, since the fields aren't in the
  live meta object returned by the backend, only in the (nonexistent) doctype
  config.
- **Quick-entry vs. full-form filtering** — ruled out, since the full form was used
  and the fields are absent from the DOM and from `frappe.get_meta` alike, not just
  hidden by the quick-entry dialog's field subset.

The fields were simply never created on this site, and no app in the repo currently
defines them.

## Site 2 Blocker

ucc.site is exposed only via an ngrok tunnel (`guidable-capitol-hug.ngrok-free.dev`),
which is currently offline. The site's own status for these fields is unknown until
the tunnel is restarted and the check can be repeated.

## Recommended Next Steps

1. Create the five Custom Fields on Employee through code — e.g. `create_custom_fields`
   called from a patch or an `after_migrate` hook, plus a fixtures JSON entry if
   that is the convention this repo already follows for other custom fields. Make
   the creation idempotent (safe to re-run).
2. Field order / `insert_after` chain: `status` → `id_section` → `ktp_no` →
   `tax_section` → `npwp_no` → `tax_status`.
3. After adding the definitions, run `bench --site <site> migrate` and
   `bench --site <site> clear-cache`, then hard-refresh the browser.
4. Restart the ngrok tunnel for ucc.site and repeat this same check there before
   assuming the fix needs to be applied to both sites identically.

## Open Questions

- Does ucc.site actually have these fields? Unknown until the tunnel is restarted —
  it's possible the fields exist there and indo-company is the outlier, or neither
  site has them.
- Which app should own these fields — `payroll_indonesia` (since they're
  payroll/tax-related) or `erpnext_indonesia_localization` (since it already owns
  other Indonesia-specific localization custom fields)? Right now neither app
  defines them, so this needs a decision before the fix is implemented.
- Were these fields ever actually defined in code, or were they always created
  by hand / through Customize Form directly on whichever site the user saw them
  on two days ago? If the latter, recreating them in code is a new piece of work,
  not a restoration of something that regressed.
