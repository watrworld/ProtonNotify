#!/usr/bin/env python3

"""ProtonNotify: local Proton Mail notifications for Termux."""

import imaplib
from email import policy
from email.parser import BytesHeaderParser
import ssl
import json
import time
import logging
import subprocess
import os
import sys
import fcntl
from pathlib import Path

VERSION = "0.1.3"
BASE = Path(__file__).resolve().parent
CONFIG_FILE = BASE / "config.json"
STATE_FILE = BASE / "state.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger("ProtonNotify")


def load_config():
    config = json.loads(CONFIG_FILE.read_text())

    if config["host"] != "127.0.0.1":
        raise ValueError("Only localhost Bridge is supported")

    if config["mode"] not in ("idle", "poll"):
        raise ValueError("Mode must be idle or poll")

    if config["poll_interval_seconds"] < 1:
        raise ValueError("Invalid polling interval")

    if not 1 <= config["idle_timeout_seconds"] <= 1740:
        raise ValueError("Invalid IDLE timeout")

    if config["reconnect_delay_seconds"] < 1:
        raise ValueError("Invalid reconnect delay")

    return config


def get_password():
    result = subprocess.run(
        ["pass", "show", "protonnotify/bridge"],
        capture_output=True,
        text=True,
        check=True,
        timeout=120
    )
    return result.stdout.splitlines()[0]


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {}


def save_state(state):
    temporary = STATE_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(state))
    temporary.replace(STATE_FILE)


def get_subject(mail, uid):
    try:
        status, data = mail.uid(
            "FETCH", str(uid),
            "(BODY.PEEK[HEADER.FIELDS (SUBJECT)])"
        )

        if status != "OK":
            return "(Subject unavailable)"

        for item in data:
            if isinstance(item, tuple):
                headers = BytesHeaderParser(
                    policy=policy.default
                ).parsebytes(item[1])

                subject = str(headers.get("Subject", ""))
                subject = " ".join(subject.split())

                if not subject:
                    return "(No subject)"

                if len(subject) > 150:
                    subject = subject[:147] + "..."

                return subject

    except imaplib.IMAP4.abort:
        raise
    except (imaplib.IMAP4.error, ValueError, UnicodeError):
        pass

    return "(Subject unavailable)"


def notify(count, subjects=None):
    message = (
        "You have a new email"
        if count == 1
        else f"You have {count} new emails"
    )

    title = "ProtonNotify"
    content = message

    if subjects:
        title = message
        content = "\n".join(subjects)

        remaining = count - len(subjects)
        if remaining > 0:
            content += f"\nAnd {remaining} more..."

    subprocess.run(
        [
            "termux-notification",
            "--id", "2026",
            "--title", title,
            "--content", content,
            "--priority", "high"
        ],
        check=True,
        timeout=15
    )

    log.info("Notification sent: %s", message)


def connect(config, password):
    context = ssl.create_default_context(
        cafile=str(BASE / config["certificate"])
    )

    mail = imaplib.IMAP4(
        config["host"],
        config["port"],
        timeout=30
    )

    try:
        mail.starttls(ssl_context=context)
        mail.login(config["username"], password)

        status, _ = mail.select("INBOX", readonly=True)
        if status != "OK":
            raise RuntimeError("Unable to open INBOX")

        return mail
    except Exception:
        mail.shutdown()
        raise


def check_mail(mail, state, username, validity, config):

    reset = (
        state.get("uidvalidity") != validity
        or state.get("username") != username
        or "last_uid" not in state
    )

    last_uid = 0 if reset else state["last_uid"]
    criteria = "ALL" if reset else f"UID {last_uid + 1}:*"

    status, data = mail.uid("SEARCH", None, criteria)
    if status != "OK":
        raise RuntimeError("UID search failed")

    uids = [
        int(uid)
        for uid in (data[0] or b"").split()
    ]

    newest = max(uids, default=0)

    if reset:
        state.update(
            username=username,
            uidvalidity=validity,
            last_uid=newest
        )
        save_state(state)
        log.info("Inbox baseline established: UID %s", newest)
        return

    new_uids = [uid for uid in uids if uid > last_uid]

    if new_uids:
        subjects = None

        if config.get("show_subject", False):
            subjects = [
                get_subject(mail, uid)
                for uid in sorted(new_uids)[-5:]
            ]

        notify(len(new_uids), subjects)
        state["last_uid"] = max(new_uids)
        save_state(state)
    else:
        log.info("No new mail")


def run():
    config = load_config()
    password = get_password()
    state = load_state()

    log.info("ProtonNotify v%s starting", VERSION)
    log.info("Mode: %s", config["mode"])

    while True:
        mail = None

        try:
            mail = connect(config, password)
            log.info("Secure connection established")

            _, values = mail.response("UIDVALIDITY")
            if not values or not values[0]:
                raise RuntimeError("Missing UIDVALIDITY")
            validity = int(values[0])

            while True:
                check_mail(
                    mail, state, config["username"], validity, config
                )

                if config["mode"] == "idle":
                    with mail.idle(
                        duration=config["idle_timeout_seconds"]
                    ) as idler:
                        for event, data in idler:
                            if event == "EXISTS":
                                break

                            if event == "BYE":
                                raise imaplib.IMAP4.abort(
                                    "Server disconnected"
                                )
                else:
                    time.sleep(config["poll_interval_seconds"])
                    mail.noop()

        except ssl.SSLCertVerificationError:
            log.error("Bridge certificate verification failed")
            sys.exit(1)

        except (
            OSError,
            RuntimeError,
            imaplib.IMAP4.error,
            subprocess.SubprocessError
        ) as error:
            log.warning("Service error: %s", type(error).__name__)

        finally:
            if mail is not None:
                try:
                    mail.shutdown()
                except OSError:
                    pass

        delay = config["reconnect_delay_seconds"]
        log.info("Reconnecting in %s seconds", delay)
        time.sleep(delay)


if __name__ == "__main__":
    os.umask(0o077)

    if sys.version_info < (3, 14):
        sys.exit("Python 3.14 or newer is required")

    with (BASE / "protonnotify.lock").open("a") as lock:
        try:
            fcntl.flock(
                lock,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        except BlockingIOError:
            sys.exit("ProtonNotify is already running")

        try:
            run()
        except KeyboardInterrupt:
            log.info("ProtonNotify stopped")
        except Exception as error:
            log.error("Startup failed: %s", type(error).__name__)
            sys.exit(1)
