"""Create a source/deliverable ZIP, excluding all local credentials and caches."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_DIRS = {"guardian", "frontend", "tests", "scripts", "docs", "data", "evidence"}
ALLOWED_ROOT = {
    "README.md",
    "START_HERE_AR.md",
    "SUBMIT_AR.md",
    "VIDEO_SCRIPT_AR.md",
    "requirements.txt",
    "requirements-dev.txt",
    "requirements.lock.txt",
    "pyproject.toml",
    ".gitignore",
    ".env.example",
}
FORBIDDEN = {"runtime", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".git"}


def main():
    selected = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if not path.is_file() or path.is_symlink() or any(p in FORBIDDEN for p in relative.parts):
            continue
        if path.suffix in (".pyc", ".db", ".zip") or path.name == "MANIFEST.sha256":
            continue
        if relative.parts[0] in ALLOWED_DIRS or str(relative) in ALLOWED_ROOT:
            selected.append(path)
    selected.sort()
    # Check actual known local credentials without printing them.
    credential_file = ROOT / "runtime/credentials.json"
    credentials = (
        json.loads(credential_file.read_text()).values() if credential_file.exists() else []
    )
    private_key_pattern = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
    for path in selected:
        contents = path.read_bytes()
        if private_key_pattern.search(contents):
            raise RuntimeError("Unexpected private key marker in " + str(path.relative_to(ROOT)))
        if any(token.encode() in contents for token in credentials):
            raise RuntimeError("Credential detected in " + str(path.relative_to(ROOT)))
    manifest = ROOT / "MANIFEST.sha256"
    manifest.write_text(
        "".join(
            f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n"
            for p in selected
        )
    )
    archive = ROOT.parent / "PHARMA_GUARDIAN_BELMO_PHASE2_1.0.1.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in [*selected, manifest]:
            z.write(p, "pharma-guardian/" + p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert not any(any(x in name.split("/") for x in FORBIDDEN) for name in z.namelist())
    report = {
        "archive": archive.name,
        "files": len(selected) + 1,
        "bytes": archive.stat().st_size,
        "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "crc_check": "PASS",
        "known_credentials_excluded": True,
    }
    (ROOT.parent / "PHARMA_GUARDIAN_BELMO_PHASE2_1.0.1.sha256").write_text(
        report["sha256"] + "  " + archive.name + "\n"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
