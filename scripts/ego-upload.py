#!/usr/bin/env python3
"""Upload a GNOME Shell extension bundle to extensions.gnome.org via API v1."""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile

API_BASE = "https://extensions.gnome.org/api/v1"
USER_AGENT = "smooth-overview-exit-ego-upload/1.0 (+https://github.com/GDNDZZK/smooth-overview-exit)"
TIMEOUT = 60
FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}


class UploadError(Exception):
    pass


def validate_zip(path: str) -> dict:
    try:
        with zipfile.ZipFile(path) as zf:
            names = set(zf.namelist())
            if not {"metadata.json", "extension.js"} <= names:
                raise UploadError(f"{path}: must contain metadata.json and extension.js at root")
            meta = json.loads(zf.read("metadata.json"))
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        raise UploadError(f"{path}: invalid zip ({exc})") from None

    if not isinstance(meta, dict) or not meta.get("uuid") or not meta.get("url"):
        raise UploadError(f"{path}: metadata.json must include uuid and url")
    if "version" in meta:
        raise UploadError(f"{path}: metadata.json must not set deprecated 'version' field")
    return meta


def post_json(url: str, data: bytes, headers: dict) -> tuple[int, object]:
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read().decode("utf-8") or "null"
            return resp.status, json.loads(raw)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw) if raw else None
        except ValueError:
            body = raw[:300]
        return exc.code, body
    except (urllib.error.URLError, TimeoutError) as exc:
        raise UploadError(f"network error calling {url}: {exc}") from None


def format_error(body: object, status: int) -> str:
    if isinstance(body, dict):
        for key in ("detail", "non_field_errors", "source", "error"):
            if body.get(key):
                return f"{body[key]} (HTTP {status})"
        safe = {k: v for k, v in body.items() if k != "token"}
        return f"{json.dumps(safe)[:300]} (HTTP {status})"
    if isinstance(body, list) and body:
        return f"{'; '.join(map(str, body))[:300]} (HTTP {status})"
    return f"{str(body)[:300]} (HTTP {status})" if body else f"HTTP {status}"


def login(base: str, username: str, password: str) -> str:
    data = urllib.parse.urlencode({"login": username, "password": password}).encode()
    status, body = post_json(f"{base}/accounts/login/", data, FORM_HEADERS)
    if status != 200:
        raise UploadError(f"login failed: {format_error(body, status)}")
    token_obj = body.get("token") if isinstance(body, dict) else None
    token = token_obj.get("token") if isinstance(token_obj, dict) else None
    if not isinstance(token, str) or not token:
        raise UploadError("login succeeded but response contained no token")
    return token


def build_multipart(fields: dict[str, str], file_field: str, path: str) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = [
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n"
        ).encode()
        for name, value in fields.items()
    ]
    with open(path, "rb") as f:
        payload = f.read()
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; '
            f'filename="{os.path.basename(path)}"\r\n'
            "Content-Type: application/zip\r\n\r\n"
        ).encode()
        + payload
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def upload(base: str, token: str, zip_path: str) -> object:
    body, content_type = build_multipart(
        {"shell_license_compliant": "true", "tos_compliant": "true"},
        "source",
        zip_path,
    )
    status, reply = post_json(
        f"{base}/extensions",
        body,
        {"Content-Type": content_type, "Authorization": f"Token {token}"},
    )
    if status != 201:
        raise UploadError(f"upload failed: {format_error(reply, status)}")
    return reply


def logout(base: str, token: str) -> None:
    data = urllib.parse.urlencode({"revoke_token": "true"}).encode()
    try:
        status, body = post_json(
            f"{base}/accounts/logout/",
            data,
            {**FORM_HEADERS, "Authorization": f"Token {token}"},
        )
        if status != 200:
            print(f"warning: logout returned {format_error(body, status)}", file=sys.stderr)
    except UploadError as exc:
        print(f"warning: logout failed ({exc})", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload a GNOME extension zip to extensions.gnome.org")
    parser.add_argument("zip", help="Path to the .shell-extension.zip bundle")
    parser.add_argument("--base", default=API_BASE, help="EGO API base URL")
    args = parser.parse_args()

    username = os.environ.get("EGO_USERNAME", "").strip()
    password = os.environ.get("EGO_PASSWORD", "")

    try:
        if not username or not password:
            raise UploadError("EGO_USERNAME and EGO_PASSWORD environment variables are required")
        meta = validate_zip(args.zip)
        print(f"Uploading {meta['uuid']} ({meta.get('version-name', 'unversioned')}) to extensions.gnome.org...")
        token = login(args.base, username, password)
        try:
            reply = upload(args.base, token, args.zip)
        finally:
            logout(args.base, token)
    except UploadError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if isinstance(reply, dict):
        summary = {k: reply[k] for k in ("extension", "version", "status", "link") if k in reply}
        print(f"Uploaded successfully: {json.dumps(summary)}")
    else:
        print("Uploaded successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
