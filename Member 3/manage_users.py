"""Look after the accounts in this copy of Stego Studio (run it in the Member 3 folder).

    python manage_users.py list
    python manage_users.py reset-password someone@gmail.com     (asks for the new password)
    python manage_users.py verify someone@gmail.com             (marks the e-mail as confirmed)
    python manage_users.py delete someone@gmail.com

Accounts are stored in data/stego.db on the computer (or GitHub Codespace) that runs the website. A friend's
copy has its own accounts, so an account made there does not exist here, and the other way round.
Stop the website before changing anything.
"""
from __future__ import annotations

import getpass
import sys

from werkzeug.security import generate_password_hash

import db
from handles import normalize_handle

MIN_PASSWORD = 6


def user_for(raw: str):
    try:
        handle, _ = normalize_handle(raw)
    except ValueError as exc:
        sys.exit(str(exc))
    u = db.one("SELECT * FROM users WHERE handle=?", handle)
    if not u:
        sys.exit(f"No account for {handle} in {db.DB}. Use 'list' to see all accounts.")
    return u


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("list", "reset-password", "verify", "delete"):
        print(__doc__)
        return 2
    db.init()
    cmd = argv[0]
    if cmd == "list":
        rows = db.all_("SELECT handle,first_name,last_name,verified,email_confirmed,created FROM users ORDER BY id")
        print(f"{db.DB}\n{len(rows)} account(s)")
        for r in rows:
            state = "e-mail confirmed" if r["email_confirmed"] else ("usable, e-mail not confirmed" if r["verified"] else "waiting for code")
            print(f"  {r['handle']:36} {(r['first_name'] + ' ' + r['last_name']).strip():22} {state:30} {r['created']}")
        return 0
    if len(argv) != 2:
        print(__doc__)
        return 2
    u = user_for(argv[1])
    if cmd == "reset-password":
        pw = getpass.getpass("New password: ")
        if len(pw) < MIN_PASSWORD:
            sys.exit(f"Use at least {MIN_PASSWORD} characters.")
        if getpass.getpass("Again: ") != pw:
            sys.exit("The two passwords differ.")
        db.run("UPDATE users SET password_hash=? WHERE id=?", generate_password_hash(pw), u["id"])
        print(f"Password changed for {u['handle']}.")
    elif cmd == "verify":
        db.run("UPDATE users SET verified=1, email_confirmed=1, code_hash=NULL, code_expires=NULL, code_attempts=0 WHERE id=?", u["id"])
        print(f"{u['handle']} is marked as confirmed.")
    else:
        if input(f"Delete {u['handle']} and everything stored for it? Type the e-mail to confirm: ").strip().lower() != u["handle"]:
            sys.exit("Not deleted.")
        for g in db.all_("SELECT file FROM user_gallery WHERE user_id=?", u["id"]):
            for name in (f"{g['file']}.png", f"{g['file']}.thumb.jpg"):
                (db.DATA / "gallery" / name).unlink(missing_ok=True)
        db.run("DELETE FROM user_gallery WHERE user_id=?", u["id"])
        if u["avatar"]:
            (db.DATA / "avatars" / u["avatar"]).unlink(missing_ok=True)
        db.run("DELETE FROM users WHERE id=?", u["id"])
        print("Deleted.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
