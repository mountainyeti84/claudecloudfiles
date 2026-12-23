---
name: ae-meta-dashboard
description: Refresh the Absolute Escapes Meta Ads month-to-date dashboard (WHW guide completed registrations, cost per registration, CTR (all), US traffic) with data through yesterday, rewrite Andy's "What we're seeing" notes, then republish the claude.ai artifact and the Netlify page. Use for the daily scheduled refresh, or when asked to "update the Absolute Escapes dashboard" / "bring the AE Meta page up to date".
---

# Absolute Escapes Meta Ads dashboard: daily refresh

The page is built from one JSON data file by `build.py` + `template.html` in this folder.
Your job each run: pull fresh numbers from Meta, write the data file, rewrite the notes, build, check, publish.

**Where it lives**
- Artifact: https://claude.ai/artifact/RP8cipGYZeWQiwahp9bGbu (slug `c572625d-0001-4ac5-bbe7-a8b2eb6c8fb4`; update it with the full `index.html`)
- Netlify: https://absolute-escapes-dec-2026-ads.netlify.app (site id in `deploy_netlify.sh`; the token is a network secret the proxy adds for api.netlify.com, never put a token anywhere)
- Meta ad account `17405747` ("Absolute Escapes", GBP)

## 1. Work out the period

Use UK time. `end` = yesterday. `start` = the 1st of `end`'s month. (On the 1st of a month this gives the full previous month, final numbers. On the 2nd the page rolls over to the new month.)
`pulled` = today. Get weekday names from the calendar (`python3 -c "import datetime;..."`), never from memory: past versions of this page got them wrong.

## 2. Get yesterday's data file as the base

Use `data/<YYYY-MM>.json` in this folder (saved by the previous run) as `$SCRATCH/base.json`. If it is missing, read the artifact with `mcp__claude-artifacts__read_artifact` (slug above, all parts), save the HTML to a file and run
`python3 extract_data.py <that file> > $SCRATCH/base.json`.
That gives the previous run's data: campaign labels, colours, budget notes, markers and notes to build on.
If the base's month differs from `start`'s month, this is a new month: keep `subtitle`, `group_labels` and each campaign's `name`/`label`/`full`/`color`/`group`; reset `markers` to only events inside the new period; write fresh notes. `data/2026-12.json` in this folder is a known-good example of the format.

## 3. Pull from Meta

Load the tools with ToolSearch (`select:mcp__Meta_Ads_Connector__ads_get_ad_entities,mcp__Meta_Ads_Connector__ads_account_get_activity_logs`). If a call fails with "Tool definitions have changed", reload with ToolSearch and retry once without `tool_version_hash`. If they are missing or return an auth error, stop and report "Meta connector needs reconnecting" (do not publish anything).
Every call needs: `ad_account_id` "17405747", `advertiser_job` "report_measure_or_look_up", `advertiser_request` "Daily refresh of the Absolute Escapes month-to-date Meta Ads dashboard", `client_conversation_id` (any fixed 20-char string for the run), `client_model` (your model id), `include_additional_context` false, `time_range` {"since": start, "until": end}. Follow `next_cursor` until it's gone. Filters and sorts are sometimes ignored at ad level, so filter rows yourself.

| Pull | level | time_increment | fields |
|---|---|---|---|
| A. account totals | account | – | amount_spent, impressions, reach, frequency, clicks, link_click, omni_complete_registration, lead |
| B. account daily | account | 1 | amount_spent, impressions, clicks, ctr, omni_complete_registration |
| C. campaign totals | campaign | – | name, effective_status, daily_budget, amount_spent, impressions, clicks, link_click, omni_landing_page_view, omni_complete_registration, lead |
| D. campaign daily | campaign | 1 | name, amount_spent, omni_complete_registration |
| E. ads | ad | – | name, campaign_name, effective_status, amount_spent, impressions, clicks, omni_complete_registration |
| F. activity log | `ads_account_get_activity_logs`, `start_time` = start (ISO), all pages | | |

## 4. Write the data file (`$SCRATCH/data.json`)

Schema (see `data/2026-12.json`):
- `period` {start,end}, `pulled`, `subtitle`, `group_labels`, `footer_extra` (short factual extras, e.g. US daily budgets, paused campaigns).
- `account`: from A. `frequency` as a number, `link_clicks` = link_click.
- `campaigns`: every campaign with spend in the period, from C.
  - `group`: "signup" for the UK WHW guide campaigns (registration-focused), "traffic" for the READY US … traffic campaigns. A new campaign: decide from its name/objective, give it a short `label` and a `color` (signup colours in order: teal, blue, gold, then slate).
  - `status`: effective_status (ACTIVE/PAUSED…). `note`: start date, daily budget and any budget change ("£35/day since 15 Dec"), and "goal: leads" if it optimises for leads.
  - numbers: spend, impressions, clicks, link_clicks, registrations, leads; traffic campaigns also `lpv`. A traffic campaign can record the odd registration: put it on the campaign (the page shows it separately and keeps WHW cost per registration on sign-up campaigns only), but leave it out of `daily` and `ads`, which cover sign-up campaigns only.
- `daily`: one row per date start..end: `date`, `ctr` (account CTR all % from B), `spend` = sum of the sign-up campaigns' spend that day (D), `regs` = {label: registrations} for sign-up campaigns with >0 that day (D).
- `ads`: from E, ads with ≥1 registration (`campaign` = the campaign's label, optionally " · second copy" etc.; `paused` true unless ACTIVE). The page shows the ones with 3+.
- `markers`: dashed lines on the chart for real events from F or campaign starts (launch of a campaign, budget moved). Keep it to 1–3. `shade: true` on at most one.
- `notes`: see step 5.

Then build: `python3 build.py $SCRATCH/data.json $SCRATCH/out`. It refuses to build if totals don't reconcile (campaigns vs account, daily vs totals, ads vs campaigns). If it fails, the data is wrong: re-check the pulls (Meta revises recent days, so pull everything fresh rather than mixing old and new numbers). Small rounding (pennies) is tolerated.

## 5. Rewrite "What we're seeing" (Andy's commentary)

Write as Andy Moore (Ads Yeti), using the `andy-voice` skill if it is available: British English, first person, conversational, practical, honest, no agency jargon, short paragraphs. 4 notes plus the full-width "Guide sign-ups vs enquiries" note (`wide: true`), which always gives month-to-date registrations and the website Lead count split by campaign, and the caveat that the lead number should be checked against the CRM.

Hard rules (this publishes without anyone checking first):
- Every number must come from the data file, worked out with a script, not mental arithmetic. Every weekday must come from the calendar.
- Only describe changes that are in the activity log, with the date and who made them ("I" for Andy Moore's changes, "we" or the person's first name for others). Never invent a change, a reason for a change, or a plan. Plans already stated in yesterday's notes can stay if still true; otherwise describe what the numbers show and keep suggestions tentative ("worth looking at…").
- Keep what still holds from yesterday's notes and refresh its figures; replace anything the data no longer supports. Call out yesterday's result plainly, good or bad.
- No emojis, no hype.

## 6. Check, publish, report

1. `NODE_PATH=$(npm root -g) node render_check.js $SCRATCH/out/dashboard.html $SCRATCH/shot.png`: must print scrollWidth 1280, chart ok, no JS errors, mobile scrollWidth 390. Look at the screenshot (crop with PIL) before publishing.
2. Update the artifact with the claude-artifacts tools: `get_artifact` (slug above) for `version` and `read`; `list_files`; then `publish_files` with `slug`, `base_version` = that version, `files` [{"as":"index.html","path":"$SCRATCH/out/index.html"}], label "Data to <end>", and `shared_live` = the `read` value if it is users, org or public. (Call `guide` topic pages once per session before the first publish. If refused as a conflict, use the version it hands back and publish again.) Tell Andy the artifact was "updated", not "published".
3. Netlify: `bash deploy_netlify.sh $SCRATCH/out/index.html`. A 401/403 means the Netlify secret isn't on this environment: say so.
4. Reply with a 4–6 line summary: period, spend, registrations, cost per registration, yesterday's registrations and cost, any changes found in the activity log, and both links. Note anything that failed.

Do not create pull requests. Committing is optional; if you do, use only the branch this session was told to use.
