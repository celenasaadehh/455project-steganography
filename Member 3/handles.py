"""Account names: one e-mail address = one account. Shared by the website and manage_users.py."""
from __future__ import annotations

import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_handle(raw: str):
    """Accounts are identified by e-mail address only; one account per address.

    Lower-cased and trimmed. For Gmail, dots and "+tags" in the name part are ignored
    (Gmail delivers them to the same inbox), so they cannot be used to make a second account.
    """
    h = (raw or "").strip().lower()
    if not EMAIL_RE.match(h):
        raise ValueError("Enter a valid e-mail address.")
    local, domain = h.rsplit("@", 1)
    if domain in ("gmail.com", "googlemail.com"):
        local = local.split("+", 1)[0].replace(".", "")
        h = f"{local}@gmail.com"
    return h, True
