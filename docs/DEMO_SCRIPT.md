# Human-operated competition video: 6–7 minutes

**Deliverable status:** a historical v1 continuous automated browser test recording is included in `evidence/AUTOMATED_ACCEPTANCE_RECORDING.webm`. It shows real running services and database effects, but the reviewer clicks are test automation, explicitly labeled on screen. **Record this final video yourself to demonstrate a real human decision. Do not submit the automated recording as proof of human authorization.**

Record the application window or full screen using Pop!_OS's available screen recorder or OBS. Enable your microphone if you want narration. Do not splice fabricated outcomes or replace the UI with slides. Keep the final file ≤10 minutes. Open/unlock the reviewer before recording so the key never appears; do not show the credentials file or terminal key output.

Before recording: stop the app, reset to `--as-of 2026-12-02`, start it, verify 3/3 services, retrieve the key privately, and use a clean browser tab. Prepare an extra terminal with the read-only curl commands below. Keep actual review confirmation visible in the recording.

| Time | Real action | Suggested narration |
|---|---|---|
| 0:00–0:35 | Show dashboard, date, counts, service health | “PHARMA GUARDIAN is BELMO's synthetic inventory agent. Two branches, 200 SKUs and 72,000 demand records. It makes administrative suggestions, not treatment decisions.” |
| 0:35–1:20 | Choose PG-001 stock imbalance; run | “The goal becomes a runtime investigation. Inventory and demand are separate HTTP processes reading their databases. These are local external tools, not third-party SaaS.” |
| 1:20–2:10 | Inspect timeline and transfer evidence | “The planner compares transfer and reorder using demand, expiry, donor surplus, recipient capacity and restrictions. Quantities come from queried data.” |
| 2:10–3:00 | Show no order; click Approve, give reason, check confirmation | “The agent stopped. I am now explicitly authorizing the administrative transfer as the demo pharmacist. Server-side checks run again.” |
| 3:00–3:45 | Open Orders & inbox; show independent curl | “This order and message are persisted. Inventory is reserved, not physically moved. The notification is a local test inbox.” |
| 3:45–4:30 | Run PG-002 14-day shortage; reject | “Rejection is final. It creates no order. The existing order count is unchanged, and the rejection is audited.” |
| 4:30–5:30 | Change horizon to 45 days, or change synthetic stock in Scenario lab; rerun | “A new input changes the forecast, tool path or proposal. Earlier proposals become stale after evidence changes.” |
| 5:30–6:15 | Show unknown Branch C rejection; briefly show source/tests | “Missing or invalid evidence is not invented. Tests cover authorization, retries, stale evidence, CSV, reservations and the browser.” |
| 6:15–6:45 | State limitations and measured benchmark | “The engine is constraint-based, with a 28-day moving average. Results are synthetic; PostgreSQL, production identity and physical fulfillment are not implemented.” |

Read-only verification terminal commands:

```bash
curl -s http://127.0.0.1:8001/orders | python3 -m json.tool
curl -s http://127.0.0.1:8003/messages | python3 -m json.tool
curl -s http://127.0.0.1:8001/audit | python3 -m json.tool
```

Checklist: real goal input; at least two actual tool calls; evidence; visible pause; actual human approve/reject; stable order ID; independent verification; no exposed key; no real personal data; no misleading claims; duration under ten minutes. Replay the exported file completely before upload. Check that the committee can view the video without requesting access.

For the live quick check, rehearse a compact five-minute version plus a new unseen input. The supplied guide calls the session ten minutes but lists 5+4+4 in its table; be prepared to shorten the demonstration.
