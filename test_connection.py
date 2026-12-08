#!/usr/bin/env python3

import imaplib
import ssl
import getpass
import json
from pathlib import Path

base = Path(__file__).resolve().parent
config = json.loads((base / "config.json").read_text())

context = ssl.create_default_context(
    cafile=str(base / config["certificate"])
)

username = config["username"]
password = getpass.getpass("Bridge password: ")

with imaplib.IMAP4(
    "127.0.0.1", config["port"], timeout=30
) as mail:
    mail.starttls(ssl_context=context)
    print("Secure TLS connection established.")

    mail.login(username, password)
    print("Authentication successful.")

    status, data = mail.select("INBOX", readonly=True)

    if status != "OK":
        raise RuntimeError("Unable to open INBOX")

    print(f"Inbox contains {data[0].decode()} messages.")
    print("IMAP capabilities:", mail.capabilities)
    print("Connection test successful!")
