# ProtonNotify

Lightweight, Google-free Proton Mail notifications for
GrapheneOS using Termux and Proton Mail Bridge.

Continue using the official Proton Mail Android app
without requiring Google Play Services or another
email client for notifications.

## Why ProtonNotify?

Proton Mail on Android relies on Google Play Services
for push notifications. Users running GrapheneOS
without Google Play Services may only discover new
emails when they manually open the Proton Mail app.

ProtonNotify provides an independent, entirely local
notification mechanism without replacing the official
Proton Mail application.

## Status

Version 0.1.3 - First public experimental release.

ProtonNotify is an independent community utility, not a production-supported Proton application.

The project has been tested on GrapheneOS over
multiple days, including Wi-Fi and cellular usage.

## Features

- Entirely local notification service
- Native Android notifications through Termux:API
- IMAP IDLE or configurable interval polling
- Read-only mailbox access
- No message body downloads by the notification script
- No external notification server
- No Google Play Services dependency
- Verified STARTTLS connection to Proton Bridge
- GPG-encrypted credential storage
- Persistent message UID tracking
- Automatic reconnection
- No third-party Python dependencies
- Single-command service startup
- Persistent background sessions using tmux
- Bridge synchronization readiness check
- Optional startup reminder after device reboot
- Optional email subject previews
- International subject decoding
- Generic notifications by default

## Architecture

    Proton Mail servers
            |
    Encrypted connection
            |
    Proton Mail Bridge (Termux)
            |
    Local IMAP with STARTTLS
            |
    ProtonNotify (Python)
            |
    Termux:API Android notification

All components except the Proton servers run locally
on the Android device.

No additional server, cloud service or email client
is required.

## Requirements

- GrapheneOS or compatible Android environment
- Paid Proton Mail subscription
- Termux
- Termux:API Android application
- Termux:Boot (optional, for reboot reminders)
- Python 3.14 or newer
- Proton Mail Bridge for Termux
- GnuPG and pass
- OpenSSL command-line tools
- tmux

SSH is optional but recommended for initial
configuration from a desktop computer.

## Repository structure

    protonnotify/
    ├── proton_notify.py
    ├── test_connection.py
    ├── start.sh
    ├── boot-reminder.sh
    ├── config.example.json
    ├── README.md
    ├── LICENSE
    └── .gitignore

The following files are generated locally and must
not be committed to the repository:

    config.json
    bridge-cert.pem
    state.json
    protonnotify.lock

## Installation

### 1. Install Android applications

Install the following from F-Droid or NeoStore using
the same F-Droid repository and signing source:

- Termux
- Termux:API
- Termux:Boot (optional)

Install them in the same Android user profile.

Allow notifications and necessary network permissions.
Set Termux and Termux:API battery usage to Unrestricted.

If using Termux:Boot, open the application at least
once after installing it.

### 2. Install Termux packages

    pkg update
    pkg install python termux-api proton-bridge
    pkg install pass gnupg openssl-tool tmux

Verify the Python version:

    python --version

Python 3.14 or newer is required for native IMAP IDLE
support.

Optional SSH support:

    pkg install openssh
    passwd
    sshd

Termux SSH listens on port 8022 by default.

Use SSH key authentication for permanent installations.
Do not expose SSH or Bridge to the public Internet.

SSH is not required during normal operation and should
only be enabled when needed for maintenance.

### 3. Obtain ProtonNotify

Clone this repository or download its files into:

    ~/protonnotify

For manual installation, place the project files in
that directory.

    cd ~/protonnotify

### 4. Configure GPG

    export GPG_TTY=$(tty)
    gpg --quick-generate-key ProtonBridge default default 0

Choose a strong, unique GPG passphrase.

If prompted using a terminal dialog, press Tab to
move between passphrase and confirmation fields.

Initialize the password store:

    pass init ProtonBridge

If an existing password store is configured, use it
rather than reinitializing it.

Test encryption and decryption:

    pass insert test/bridge
    pass show test/bridge
    pass rm -f test/bridge

Use a dummy password for this test.

### 5. Configure Proton Bridge

    export GPG_TTY=$(tty)
    gpg-connect-agent updatestartuptty /bye
    proton-bridge --cli

At the Bridge prompt, enter:

    login

Authenticate using your Proton account credentials
and two-factor authentication if enabled.

Allow mailbox synchronization to complete.

Wait for:

    A sync has finished

At the Bridge prompt, enter:

    info

Record the IMAP username and Bridge-generated password.

Typical settings:

    Host: 127.0.0.1
    Port: 1143
    Security: STARTTLS

Keep Bridge running in a separate terminal session
during initial configuration.

### 6. Test Android notifications

    termux-battery-status

The command should return JSON battery information.

    termux-notification --title "ProtonNotify" \
      --content "Hello world!"

If either command hangs, verify that the separate
Termux:API Android application is installed.

Installing only the termux-api command-line package
is not sufficient.

### 7. Configure TLS certificate

From the ProtonNotify directory:

    openssl s_client -starttls imap \
      -connect 127.0.0.1:1143 \
      -showcerts </dev/null 2>/dev/null |
      openssl x509 -outform PEM > bridge-cert.pem

Inspect the certificate:

    openssl x509 -in bridge-cert.pem \
      -noout -subject -fingerprint -sha256

This procedure uses trust on first use.

Independently verify the certificate against the
Bridge-generated certificate before trusting it.

Do not disable TLS certificate validation.

### 8. Configure ProtonNotify

    cp -n config.example.json config.json
    chmod 600 config.json

Set the username in config.json to your Proton address.

Verify that the configured port matches the IMAP
settings provided by Proton Bridge.

Store the Bridge-generated password:

    export GPG_TTY=$(tty)
    gpg-connect-agent updatestartuptty /bye
    pass insert protonnotify/bridge

This is NOT your regular Proton account password.

### 9. Test the connection

    python test_connection.py

Enter the Bridge-generated password when prompted.

Verify that TLS validation, authentication and
read-only inbox access succeed.

The IMAP capabilities should include IDLE.

### 10. Test the notification service

With Bridge still running and synchronized:

    python proton_notify.py

The first run establishes an inbox baseline without
notifying about existing messages.

Expected output:

    ProtonNotify v0.1.3 starting
    Mode: idle
    Secure connection established
    Inbox baseline established: UID ...

Send yourself a new email to test notifications.

Press Ctrl+C to stop the notification service.

Exit the manually started Bridge session using:

    exit

Both manually started services must be stopped
before using the automated startup script.

## Normal operation

### Start both services

Make the startup script executable:

    chmod 700 ~/protonnotify/start.sh

Start ProtonNotify and Proton Bridge:

    ~/protonnotify/start.sh

Enter your GPG passphrase when requested.

The startup script:

1. Initializes the GPG agent.
2. Unlocks the encrypted password store.
3. Acquires a Termux wake lock.
4. Starts Proton Bridge in a detached tmux session.
5. Waits for Bridge mailbox synchronization.
6. Starts ProtonNotify in another detached session.

The services continue running when the SSH
connection is closed.

### Optional shell alias

For Bash users, create a shorter startup command:

    echo "alias notify='~/protonnotify/start.sh'" >> ~/.bashrc
    source ~/.bashrc

Only add this alias once.

From then on, start both services using:

    notify

### Verify service status

    tmux ls

Expected sessions:

    bridge
    protonnotify

Verify the actual processes:

    pgrep -af proton-bridge
    pgrep -af proton_notify.py

### View notification logs

    tmux capture-pane -p -S -200 -t protonnotify |
      grep -v '^[[:space:]]*$'

### View Bridge logs

    tmux capture-pane -p -S -200 -t bridge |
      grep -v '^[[:space:]]*$'

### Access a running session

    tmux attach -t protonnotify

Or:

    tmux attach -t bridge

Detach without stopping the service by pressing
Ctrl+B, releasing the keys, and then pressing D.

Alternatively, from another terminal:

    tmux detach-client -s protonnotify
    tmux detach-client -s bridge

### Stop both services

    tmux kill-session -t protonnotify

For a graceful Bridge shutdown:

    tmux send-keys -t bridge exit Enter

Verify that both processes have stopped.

Release the wake lock if it is no longer needed
by another Termux task:

    termux-wake-unlock

### Restart both services

Stop both services as described above, then run:

    ~/protonnotify/start.sh

The saved inbox state is preserved.

Do not delete state.json during a normal restart.

## Reboot recovery

Android and GrapheneOS updates may reboot the device.
This stops Proton Bridge, ProtonNotify and tmux.

The GPG agent also loses its cached passphrase.

Fully unattended startup is intentionally not
implemented because the GPG private key is protected
by a passphrase.

Instead, Termux:Boot can display a reminder after
device startup.

### Configure the boot reminder

Install the supplied boot reminder script:

    mkdir -p ~/.termux/boot
    cp ~/protonnotify/boot-reminder.sh ~/.termux/boot/protonnotify.sh
    chmod 700 ~/.termux/boot/protonnotify.sh

Test the reminder manually:

    ~/.termux/boot/protonnotify.sh

After a device reboot:

1. Receive the startup reminder.
2. Open Termux.
3. Run notify, if the alias was configured.

   Otherwise run:

       ~/protonnotify/start.sh

4. Enter your GPG passphrase.
5. Wait for Bridge synchronization and service startup.

No SSH connection or desktop computer is required.

The reminder script does not start an SSH server
or store any passwords.

Actual automatic reminder delivery after reboot
remains to be validated.

## Configuration

### mode

    idle - Wait for IMAP server events.
    poll - Check at configurable intervals.

Default: idle.

### poll_interval_seconds

Polling interval.

Default: 300 seconds (5 minutes).

Only applies to polling mode.

### idle_timeout_seconds

Maximum duration of one IDLE session.

Default: 240 seconds.

The service renews its IDLE session and checks
for new messages between sessions.

### reconnect_delay_seconds

Delay before retrying a failed connection.

Default: 30 seconds.

### show_subject

Display email subjects in Android notifications.

Default: false.

To enable subject previews, edit config.json:

    "show_subject": true

Only the Subject header is retrieved. Message bodies
are not downloaded and messages are not marked as read.

Up to five subjects are displayed per notification,
with a maximum of 150 characters per subject.

Subject previews may expose private information on
the lock screen. Review Android notification privacy
settings before enabling this option.

Changes take effect after restarting ProtonNotify.

## Troubleshooting

### SSH connection refused

A device reboot stops the SSH server.

Open Termux and start it manually:

    sshd

Use port 8022 instead of port 22.

Verify the device's current IP address.

When maintenance is finished, SSH can be stopped:

    pkill -x sshd

This may disconnect active SSH sessions but does
not stop services running in detached tmux sessions.

### Termux:API commands hang

Verify that Termux:API is installed as an Android
application in the same user profile as Termux.

Check application permissions and battery settings.

### Bridge cannot detect a password manager

Verify that pass is initialized and GPG can decrypt
stored credentials.

When using SSH, run:

    export GPG_TTY=$(tty)
    gpg-connect-agent updatestartuptty /bye

Restart Bridge and enter the GPG passphrase.

Do not regenerate the GPG key unnecessarily.

### Bridge reports that the account is locked

Allow mailbox synchronization and initialization
to finish before running the info command again.

### Certificate verification failure

Check that the saved certificate matches the current
Bridge certificate.

Never automatically replace a trusted certificate
without verifying the replacement.

### ProtonNotify reports ConnectionRefusedError

Verify that Proton Bridge is actually running.

    pgrep -af proton-bridge

A tmux session existing does not necessarily mean
that its intended service is running.

Use the startup script to start both services
in the correct sequence.

### Phantom notifications after restarting

During initial testing, ProtonNotify generated
notifications for messages that appeared during
Bridge mailbox synchronization.

The likely cause was starting the notification
service before Bridge completed its initial sync.

Version 0.1.1 introduces a synchronization readiness
check in start.sh.

The script waits for the following Bridge message:

    A sync has finished

Only then does it start ProtonNotify.

The script allows up to ten minutes for synchronization
and aborts if readiness cannot be confirmed.

This eliminated phantom notifications during a
controlled restart test.

The existing UID baseline is preserved to avoid
silently ignoring legitimate new messages received
while the service was offline.

Further testing after a full device reboot is required.

### Startup script reports synchronization timeout

Inspect the Bridge logs:

    tmux capture-pane -p -S -200 -t bridge |
      grep -v '^[[:space:]]*$'

Possible causes include:

- Network connectivity problems.
- GPG authentication problems.
- Slow mailbox synchronization.
- Changes to Bridge console output.

The readiness check currently relies on Bridge's
console message rather than a formal readiness API.

Resolve the underlying problem before restarting.

## Privacy and security

ProtonNotify does not use external notification services.
By default, the script searches message identifiers
only and notifications contain a generic message.

When subject previews are enabled, ProtonNotify
retrieves only the Subject header using IMAP BODY.PEEK.

Subjects are not deliberately written to application
logs or persistent state. They may be visible in
Android notifications, notification history and
local process arguments during notification delivery.

No sender information or message bodies are fetched
by the notification script.

Bridge itself maintains a local mailbox cache and
handles access to decrypted mail.

Bridge credentials are stored using pass and GPG.
The running Python process holds the password in memory.

The GPG passphrase is not stored in the startup script.

Manual GPG unlocking after reboot is an intentional
security decision.

SSH is optional and is not automatically started
after device reboot.

Do not publish credentials, personal configuration,
local certificates, or runtime state.

Only the local loopback address is supported for
the Bridge IMAP connection.

## Known limitations

- Requires a paid Proton Mail subscription.
- Android Bridge deployment is unofficial.
- Android may terminate background processes.
- tmux does not protect against Android terminating
  Termux itself.
- Fully unattended startup after reboot is not supported.
- GPG unlocking may require manual interaction.
- Startup readiness relies on Bridge console output.
- Tapping notifications does not open Proton Mail.
  Direct application launching and notification click
  actions were tested individually, but launching
  Proton Mail from the notification action failed.
  Android background activity-launch restrictions
  are the suspected cause.
- Additional overlay permissions are intentionally
  not required as a workaround.
- The startup script confirms session creation, not
  successful IMAP authentication. Inspect the logs
  to confirm the service is connected.
- The synchronization check relies on recent tmux
  console history and may fail if the expected
  message is absent or no longer retained.
- Both tmux session names are reserved for this utility.
- Automatic reconnection does not automatically
  restart a terminated Bridge or Python process.
- Only one account and its INBOX are monitored.
- Moving messages into INBOX can trigger notifications.
- UIDVALIDITY changes cause a new baseline.
- Notification delivery and state persistence are not
  an atomic operation; a crash between them may cause
  duplicate notifications.
- Battery consumption has not yet been measured.
- The Termux wake lock may increase battery consumption.

## Validation

Environment used for initial testing:

- Google Pixel 8 Pro
- GrapheneOS / Android 17
- Termux 0.118.3 (F-Droid)
- Python 3.14.10

Successfully tested:

- SSH access
- GPG encryption and decryption
- Proton Bridge authentication and synchronization
- Termux:API battery information
- Native Android test notifications
- STARTTLS and certificate verification
- Read-only IMAP authentication
- Server advertises IMAP IDLE capability
- End-to-end new email notifications using IMAP IDLE
- Wi-Fi operation
- Cellular operation
- Multi-day background operation
- Operation independently of SSH
- Detached tmux sessions
- Manual service recovery after device reboot
- Single-command startup
- Bridge synchronization readiness check
- Controlled restart without phantom notifications
- Manual execution of the boot reminder script
- Optional subject previews
- Basic v0.1.3 notification regression test
- Successful v0.1.3 service restart
- Secure connection following Bridge synchronization
- Clean restart without unexpected notifications

Pending validation:

- Polling mode
- Dedicated duplicate notification tests
- Controlled network interruption and reconnection
- Quantitative notification latency
- Quantitative battery consumption
- Actual Termux:Boot execution after device reboot
- Full reboot recovery using the updated startup script
- GPG cache expiration and recovery
- Multiple-subject notification formatting
- International subject decoding across languages
- Independent security review
- Other GrapheneOS and Android devices

## Roadmap

Potential improvements, subject to actual user needs:

- Simplified installation
- Improved service health monitoring
- More robust synchronization readiness detection
- Notification tap action if supported upstream
- Secure unattended startup after device unlock
- Multiple account support

The primary objective remains simplicity,
privacy and reliable notifications.

## Changelog

### v0.1.3 - 2026-12-08

First public experimental release.

- Corrected multiline subject preview formatting.
- Added a timeout to password store retrieval.
- Return a failure exit status on TLS verification errors.
- Included the boot reminder script in the repository.
- Completed source-code review and basic regression testing.
- Confirmed successful startup and synchronization.
- Documented notification launch limitations.
- Updated installation and privacy documentation.

### v0.1.2 - 2026-12-03

- Added optional email subject previews.
- Added encoded email subject decoding.
- Limited subject length and number of previews.
- Added fallback text for missing subjects.
- Preserved read-only mailbox access.
- Disabled subject previews by default.
- Avoided writing email subjects to application logs.


### v0.1.1 - 2026-12-03

- Added single-command startup script.
- Added persistent tmux service management.
- Added Bridge synchronization readiness check.
- Resolved phantom notifications in a controlled
  restart test.
- Added optional Termux:Boot startup reminder.
- Documented manual GPG unlocking after reboot.
- Documented optional startup alias.
- Updated real-world validation results.
- Updated security and troubleshooting guidance.

### v0.1.0 - 2026-11-30

- Initial proof of concept.
- Local Proton Bridge IMAP connection.
- Verified STARTTLS.
- GPG-encrypted credential storage.
- Native IMAP IDLE and configurable polling.
- Android notifications through Termux:API.
- Persistent UID tracking.
- Automatic reconnection.
- Initial installation documentation.

## References

Proton Bridge for Android:
https://github.com/exander77/proton-bridge-android

GrapheneOS community discussion:
https://discuss.grapheneos.org/d/26228-notifications-for-proton-mail-no-google-play-services-needed-part-2

Python IMAP documentation:
https://docs.python.org/3.14/library/imaplib.html

Termux API:
https://github.com/termux/termux-api

Termux Boot:
https://github.com/termux/termux-boot

tmux:
https://github.com/tmux/tmux

## Acknowledgements

Thanks to exander77 for the Proton Bridge Android port,
which makes this project possible.

Thanks also to the GrapheneOS community members who
documented running Proton Bridge through Termux,
and to the developers of Proton, Termux, GnuPG,
Python and tmux.

## License

MIT License. See LICENSE for details.

This license applies to ProtonNotify's original code.
External applications and dependencies retain their
respective licenses.

## Disclaimer

Independent community project.
Not affiliated with Proton, GrapheneOS or Termux.
Use at your own risk.
