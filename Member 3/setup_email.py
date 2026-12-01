"""One-time e-mail setup, so Stego Studio can send the 6-digit sign-up code.

    python setup_email.py

It asks for the Gmail address that will SEND the codes and its App Password, checks that the login works, and
(optionally) sends you a test code. It saves the settings in data/mail.env (private, never committed to git).
Once saved, restart the website: e-mail codes switch on by themselves.

Gmail App Password: turn on 2-Step Verification for the Google account, then open
https://myaccount.google.com/apppasswords , create one named "Stego Studio" and copy the 16 letters.
The normal Gmail password does not work. Never share or commit that password.

GitHub Codespaces alternative (nothing is written to disk): add SMTP_USER and SMTP_PASS as Codespaces secrets.
"""
from __future__ import annotations

import getpass
import os
import secrets
import sys

import mailer


def ask(prompt: str, default: str = "") -> str:
    shown = f" [{default}]" if default else ""
    value = input(f"{prompt}{shown}: ").strip()
    return value or default


def main() -> int:
    print(__doc__.split("\n\n")[0], "\n")
    current = mailer.config()
    user = ask("Sender e-mail address (the account that sends the codes)", current["SMTP_USER"])
    if "@" not in user:
        print("That is not an e-mail address.")
        return 1
    password = getpass.getpass("App Password (typing is hidden; paste the 16 letters): ").strip()
    if not password and current["SMTP_PASS"]:
        password = current["SMTP_PASS"]
    if not password:
        print("No password entered.")
        return 1
    host = port = ""
    if not user.lower().endswith(("@gmail.com", "@googlemail.com")):
        host = ask("SMTP server (for example smtp.office365.com)", current["SMTP_HOST"])
        port = ask("SMTP port (587 or 465)", str(current["SMTP_PORT"]))

    os.environ.update(SMTP_USER=user, SMTP_PASS=password, SMTP_HOST=host, SMTP_PORT=port)
    print("\nChecking the login ...")
    try:
        mailer.check_login()
    except mailer.MailError as exc:
        print(f"\nNot saved. {exc}")
        return 1
    print("Login works.")

    lines = ["# Written by setup_email.py. Private: do not share or commit this file.", f"SMTP_USER={user}", f"SMTP_PASS={password}"]
    if host:
        lines += [f"SMTP_HOST={host}", f"SMTP_PORT={port or 587}"]
    mailer.ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    mailer.ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        mailer.ENV_FILE.chmod(0o600)
    except OSError:
        pass
    print(f"Saved to {mailer.ENV_FILE}")

    if ask("Send a test e-mail to yourself now? (y/n)", "y").lower().startswith("y"):
        code = f"{secrets.randbelow(10**6):06d}"
        try:
            mailer.send(user, f"{code} is your Stego Studio code (test)",
                        f"This is a test from Stego Studio setup.\n\nSample code: {code}\n\nIf you can read this, sign-up codes will arrive.\n")
        except mailer.MailError as exc:
            print(f"The login worked but sending failed: {exc}")
            return 1
        print(f"Test e-mail sent to {user}. Check the inbox (and the spam folder).")

    print("\nDone. Restart the website (stop it with Ctrl+C, then run: python app.py).")
    print("The sender mailbox is ready. E-mail verification is mandatory: every account must confirm its e-mail with a 6-digit code (10 minutes). Restart the server now. Accounts made before must confirm the next time they sign in.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
