# Reviewer authentication usability fix - 1.0.1

## Observed problem and scope

The user's Pop!_OS screenshot shows `reviewer credential required` and zero orders. The original browser Unlock operation loaded any nonempty string and called the reviewer "loaded" before checking the server. Password-manager autofill, incomplete pastes, whitespace or a stale key could therefore appear to unlock successfully and fail only at approval. The exact local cause has not been established from screenshots alone.

## Changes

- New read-only, reviewer-protected Inventory `GET /auth/reviewer` endpoint.
- Dashboard `GET /api/auth/reviewer` forwards the entered credential; it never reads the reviewer credential from disk.
- Unlock now validates the candidate with the running server before closing the dialog or setting the in-memory reviewer credential.
- Outer pasted whitespace is trimmed. Short/non-token input is rejected with a specific instruction. Wrong valid-shaped tokens stay blocked.
- Shows character count, adds password-manager avoidance hints, and displays failures inside the modal. Browser password managers can still disregard hints; server validation is authoritative.
- New `python -m guardian.auth_check` reads the local credential privately and checks Inventory and Dashboard. It reports matching/mismatched/outdated/unavailable services without outputting credentials, regenerating keys, altering records, or approving anything.
- All order approval requirements remain in force. Unlock never approves an order or creates a session capable of bypassing the per-request credential check.

## Apply to the existing laptop installation

1. Stop the running launcher with Ctrl+C in its terminal.
2. Extract this patch over the existing project (the ZIP has paths relative to the project root):

```bash
unzip -o ~/Downloads/pharma-guardian-auth-fix.zip -d ~/Downloads/pharma-guardian
cd ~/Downloads/pharma-guardian
./scripts/start.sh
```

3. In another terminal:

```bash
cd ~/Downloads/pharma-guardian
./.venv/bin/python -m guardian.auth_check
./.venv/bin/python -m guardian.reviewer_key
```

4. Expect `INVENTORY: OK` and `DASHBOARD: OK`. Copy only the complete key produced by the second command; do not share it. Refresh the browser with Ctrl+Shift+R, reopen the mission from Recent missions (or run a new one), and use Unlock reviewer. Successful unlock displays `Reviewer verified`.
5. Independently review and explicitly approve/reject the proposal. Observe Orders & inbox.

If diagnostics show KEY_MISMATCH, restart the launcher using the intended project and PG_DATA_DIR. Do not reset the dataset or repeatedly delete credentials. OLD_SERVER means the running processes have not loaded this patch. UNAVAILABLE means a service/port is unreachable. Only share diagnostic status lines, never the reviewer key.

This patch contains application code, regression tests and evidence only. It contains no databases, runtime credentials, keys or data resets. The original full project ZIP remains a recovery source. No dependencies were added.

## Verification

The test output and JUnit XML in `evidence/auth_fix_*` record the actual run. The suite includes the original end-to-end approval/rejection tests plus immediate verification, incorrect/autofilled-shaped inputs, trimmed correct inputs, reload locking, service failure, diagnostic secrecy and stale-key diagnosis. Tests run in isolated temporary databases with real HTTP services and a real Chromium browser. The user's current local key was not accessed or used.

Final result: 41 tests passed, including both browser tests. Browser binaries removed by build-workspace maintenance were reinstalled before the successful run.
