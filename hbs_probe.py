"""Read-only probe for QNAP Hybrid Backup Sync 3.

Logs in to QTS, requests the HBS job list once, logs out and prints the shape of
the reply. Job names and other free text are hidden. It never starts, stops or
changes a job. Needs only the Python standard library.

    python hbs_probe.py NAS_ADDRESS                 # http, port 8080
    python hbs_probe.py NAS_ADDRESS --https         # https, port 443
"""

import argparse
import base64
import getpass
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

JOBS_PATH = "/cc3/v1/users/system/jobs"

# Values of these keys are shown; every other string or number is hidden.
SHOWN_KEYS = {
    "enable", "enabled", "job_type", "type", "status", "state", "result",
    "start_time", "end_time", "finish_time", "last_run_time", "next_run_time",
    "progress", "percentage", "error_code",
}
# A shown string must look like a status word, number or timestamp.
SAFE_VALUE = re.compile(r"[A-Za-z0-9 _.:+\-]{0,40}")


def redact(value, key=""):
    if isinstance(value, dict):
        return {k: redact(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, key) for v in value]
    if value is None or isinstance(value, bool):
        return value
    if key in SHOWN_KEYS and SAFE_VALUE.fullmatch(str(value)):
        return value
    return f"<{type(value).__name__}>"


def fetch(opener, request):
    with opener.open(request, timeout=30) as response:
        return response.status, response.read()


def login(opener, base, user, password):
    form = {"user": user, "pwd": base64.b64encode(password.encode()).decode()}
    for _ in range(2):
        body = urllib.parse.urlencode(form).encode()
        _, raw = fetch(opener, urllib.request.Request(f"{base}/cgi-bin/authLogin.cgi", data=body))
        root = ET.fromstring(raw)
        if root.findtext("authPassed") == "1":
            return root.findtext("authSid")
        if root.findtext("need_2sv") == "1" and "security_code" not in form:
            form["security_code"] = input("2-step verification code: ").strip()
            continue
        break
    sys.exit("Login failed. Check the user name, password and verification code.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("host", help="NAS address, e.g. 192.168.1.20")
    parser.add_argument("--https", action="store_true")
    parser.add_argument("--port", type=int)
    parser.add_argument("--insecure", action="store_true",
                        help="accept a self-signed certificate (with --https)")
    args = parser.parse_args()

    scheme = "https" if args.https else "http"
    base = f"{scheme}://{args.host}:{args.port or (443 if args.https else 8080)}"
    context = ssl.create_default_context()
    if args.insecure:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=context))

    user = input("QTS user name: ").strip()
    password = getpass.getpass("QTS password (not shown): ")

    try:
        sid = login(opener, base, user, password)
        print("Login OK")
        try:
            request = urllib.request.Request(base + JOBS_PATH, headers={"X-QNAP-SID": sid})
            status, raw = fetch(opener, request)
            print(f"GET {JOBS_PATH} -> HTTP {status}, {len(raw)} bytes")
            try:
                print(json.dumps(redact(json.loads(raw)), indent=2))
            except ValueError:
                print("The reply was not JSON.")
        except urllib.error.HTTPError as error:
            print(f"GET {JOBS_PATH} -> HTTP {error.code}")
        finally:
            query = urllib.parse.urlencode({"logout": 1, "sid": sid})
            try:
                fetch(opener, f"{base}/cgi-bin/authLogout.cgi?{query}")
                print("Logged out")
            except OSError:
                print("Logout request failed; the session will expire by itself.")
    except (OSError, ET.ParseError) as error:
        sys.exit(f"Could not talk to {base}: {error}")


if __name__ == "__main__":
    main()
