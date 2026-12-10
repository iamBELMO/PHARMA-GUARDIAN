"""Read-only local authentication diagnostic. Never prints the credential."""

import json
import sys
import httpx
from .common import BASE, DATA, INVENTORY


def main():
    path = DATA / "credentials.json"
    if not path.exists():
        print("NO_CREDENTIAL_FILE: Start the app using the same PG_DATA_DIR first.")
        return 1
    try:
        token = json.loads(path.read_text())["reviewer"]
        headers = {"Authorization": "Bearer " + token}
        all_ok = True
        with httpx.Client(timeout=6, trust_env=False) as client:
            for name, url in (
                ("INVENTORY", INVENTORY + "/auth/reviewer"),
                ("DASHBOARD", f"http://127.0.0.1:{BASE}/api/auth/reviewer"),
            ):
                try:
                    response = client.get(url, headers=headers)
                    if response.status_code == 200 and response.json().get("authenticated") is True:
                        print(name + ": OK - current file key matches the running server")
                    elif response.status_code == 403:
                        all_ok = False
                        print(
                            name
                            + ": KEY_MISMATCH - stop and restart the launcher; do not delete data or generate another key"
                        )
                    elif response.status_code == 404:
                        all_ok = False
                        print(name + ": OLD_SERVER - install the auth fix and restart the launcher")
                    else:
                        all_ok = False
                        print(name + ": HTTP_" + str(response.status_code))
                except (httpx.HTTPError, ValueError):
                    all_ok = False
                    print(name + ": UNAVAILABLE - check the launcher and selected ports")
        if all_ok:
            print(
                "NEXT: Copy the complete key from guardian.reviewer_key into the updated Unlock reviewer dialog."
            )
            print("No orders, approvals, keys, or inventory records were modified.")
        return 0 if all_ok else 1
    except (OSError, KeyError, ValueError, TypeError):
        print(
            "CREDENTIAL_FILE_ERROR: Check that you are using the intended project/data directory."
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
