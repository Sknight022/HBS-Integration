# QNAP Hybrid Backup Sync for Home Assistant

Read-only. Uses the undocumented API behind the HBS 3 web page, so a QTS or HBS
update may break it. Job list checked on a TS-469L, QTS 4.3.4.2814, HBS 3.0.220523.

## Install

1. Copy `custom_components/qnap_hbs` into the `custom_components` folder inside
   your Home Assistant config folder.
2. Restart Home Assistant.
3. Settings > Devices & services > Add integration > QNAP Hybrid Backup Sync.

## Dashboard

Needs Mushroom 5 or later (the gauges are Home Assistant's own gauge card).

1. In Developer Tools > Template, paste all of `dashboard/generate_dashboard.jinja`.
2. Copy the YAML it produces.
3. Create a new, empty dashboard, open it, then Edit > Raw configuration editor,
   replace what is there with the YAML and save.

Run it again after adding or removing HBS jobs. Keep the default entity IDs
(ending `_status`, `_progress`, `_last_run`), which the generator looks for.

## Per job

| Entity | Meaning |
|---|---|
| Status | As HBS reports it, e.g. Running, Finished |
| Progress | Percent |
| Last run | When the latest run started |
| Problem | On for Failed or Finished with warnings |

Checked every 5 minutes, or every minute while a job is running.
The account must be in the QTS administrators group (others get HTTP 403).
Accounts with 2-step verification are not supported.
