
# English carriers use 2 bits per symbol; Arabic carriers use 1 bit per symbol.
# Distributes hidden characters after spaces instead of one large block, while
# still decoding older messages. A short carrier may still contain large groups.
#
#An optional password locks the secret with AES-256-GCM (key from scrypt, the same
#settings as Member 1's image module). This module is the text carrier of the
#Stego Studio website: the site calls hide() / reveal(), which are encode_text() /
#decode_text() with the website's names.

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import unicodedata
import zlib

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# English mapping: 2 bits per invisible character.
SYMBOLS = ("​", "‌", "⁠", "⁣")
SYMBOL_TO_VALUE = {symbol: value for value, symbol in enumerate(SYMBOLS)}

# Arabic mapping: 1 bit per invisible character, placed at a word boundary.
ARABIC_BIT_SYMBOLS = ("​", "⁠")
ARABIC_SYMBOL_TO_BIT = {symbol: value for value, symbol in enumerate(ARABIC_BIT_SYMBOLS)}

MAGIC = b"TS"          # unlocked packet: TS + length + secret + CRC32
LOCKED_MAGIC = b"TL"   # locked packet:   TL + salt + nonce + AES-GCM(secret) + tag
SPREAD_MAGIC = b"DS"   # distributed packet: visible words unchanged
SPREAD_LOCKED_MAGIC = b"DL"  # distributed + AES-GCM
HEADER_BYTES = 4       # 2 magic bytes + 2-byte message length
CHECKSUM_BYTES = 4     # CRC32 for detecting accidental corruption
OVERHEAD_BYTES = HEADER_BYTES + CHECKSUM_BYTES
SALT_BYTES, NONCE_BYTES, TAG_BYTES = 16, 12, 16
LOCKED_OVERHEAD_BYTES = 2 + SALT_BYTES + NONCE_BYTES + TAG_BYTES
MAX_SECRET_BYTES = 65535

# Old messages used one long run of invisible characters. Keep that reader so
# previously sent website messages remain readable. New messages normally spread
# symbols after whitespace boundaries instead of using one block.
MIN_RUN = 8
# The website's first text format ("ZW", 4 symbols incl. U+200D) is still readable,
# so messages sent before the website switched to this module keep opening.
_LEGACY_SYMBOLS = ("​", "‌", "‍", "⁠")
_HIDDEN = set(SYMBOLS) | set(ARABIC_BIT_SYMBOLS) | set(_LEGACY_SYMBOLS)


class TextStegoError(ValueError):
    """Every error from this module; the message is safe to show to users."""


class TextPasswordError(TextStegoError):
    """A password is missing, empty or wrong."""


def _arabic_letter(character: str) -> bool:
    return (
        unicodedata.category(character).startswith("L")
        and unicodedata.name(character, "").startswith("ARABIC")
    )


def _choose_mode(carrier: str) -> str:
    if any(_arabic_letter(character) for character in carrier):
        return "Arabic (1 bit per symbol)"
    return "English (2 bits per symbol)"


def _runs(text: str) -> list[tuple[int, int]]:
    """(start, end) of every run of MIN_RUN or more invisible characters.

    Spaces and line breaks may sit inside a run, because apps that wrap long
    lines can break the hidden block in two. Any visible character ends the run.
    """
    runs, index = [], 0
    while index < len(text):
        if text[index] not in _HIDDEN:
            index += 1
            continue
        start = last = scan = index
        count = 0
        while scan < len(text) and (text[scan] in _HIDDEN or text[scan].isspace()):
            if text[scan] in _HIDDEN:
                last, count = scan, count + 1
            scan += 1
        if count >= MIN_RUN:
            runs.append((start, last + 1))
        index = last + 1
    return runs


def find_hidden(text: str) -> str:
    """The invisible symbols of a distributed or older one-block message."""
    # Ignore native emoji joiners (U+200D), which the new format never uses.
    symbols = "".join(ch for ch in (text or "") if ch in SYMBOL_TO_VALUE)
    if symbols:
        try:
            _, _, packet = _symbols_to_packet(symbols)
            if packet[:2] in (SPREAD_MAGIC, SPREAD_LOCKED_MAGIC):
                return symbols
        except TextStegoError:
            pass
    runs = _runs(text or "")
    if len(runs) > 1:
        raise TextStegoError("This text holds more than one hidden message. Paste only the message you received.")
    if not runs:
        return ""
    return "".join(ch for ch in text[runs[0][0]:runs[0][1]] if ch in _HIDDEN)


def _check_carrier(carrier: str) -> None:
    if not isinstance(carrier, str) or not carrier.strip():
        raise TextStegoError("Enter a nonempty carrier paragraph.")
    if _runs(carrier):
        raise TextStegoError("Carrier already contains a hidden message. Use clean text.")


def _check_password(password) -> None:
    """Same rule as Member 1's image module: None means no lock, otherwise a nonempty string."""
    if password is not None and (not isinstance(password, str) or not password):
        raise TextPasswordError("Enter a password, or switch Lock off.")


def _key(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**15, r=8, p=1,
                          dklen=32, maxmem=64 * 1024 * 1024)


def _clear_side(carrier: str, spot: int, step: int) -> bool:
    """True if, walking from `spot` over spaces only, the next character is visible (or the text ends).

    A hidden run may contain spaces (see _runs), so one of the carrier's own invisible
    characters that is only spaces away from the run would join it.
    """
    index = spot - 1 if step < 0 else spot
    while 0 <= index < len(carrier) and carrier[index].isspace():
        index += step
    return not (0 <= index < len(carrier)) or carrier[index] not in _HIDDEN


def insert_position(carrier: str) -> int:
    """Right after the first space, but never next to (or only spaces away from) one of the
    carrier's own invisible characters. Falls back to the end, then the start of the carrier."""
    spots = [index + 1 for index, character in enumerate(carrier) if character == " "] + [len(carrier), 0]
    for spot in spots:
        if _clear_side(carrier, spot, -1) and _clear_side(carrier, spot, +1):
            return spot
    raise TextStegoError("This text has invisible characters where the message would go. Please use a different sentence.")


def capacity_info(carrier: str) -> dict:
    """Report packet capacity; not limited by the number of carrier letters."""
    _check_carrier(carrier)
    mode = _choose_mode(carrier)
    return {
        "mode": mode,
        "max_secret_bytes": MAX_SECRET_BYTES,
        "overhead_bits": 8 * OVERHEAD_BYTES,
        "locked_overhead_bits": 8 * LOCKED_OVERHEAD_BYTES,
        "symbols_per_byte": 8 if mode.startswith("Arabic") else 4,
    }


def _packet(secret_bytes: bytes, password: str | None, *, spread: bool = False) -> bytes:
    if password is None:
        magic = SPREAD_MAGIC if spread else MAGIC
        header = magic + len(secret_bytes).to_bytes(2, "big")
        checksum = zlib.crc32(header + secret_bytes).to_bytes(4, "big")
        return header + secret_bytes + checksum
    salt, nonce = os.urandom(SALT_BYTES), os.urandom(NONCE_BYTES)
    magic = SPREAD_LOCKED_MAGIC if spread else LOCKED_MAGIC
    header = magic + salt + nonce
    return header + AESGCM(_key(password, salt)).encrypt(nonce, secret_bytes, header)


def _spread_after_spaces(carrier: str, hidden: str) -> str:
    """Distribute *all* symbols, in order, among ordinary word boundaries.

    This preserves the visible text. Short carriers still work, but symbols
    cluster more heavily and will be easy to detect by a Unicode scanner.
    """
    spots = [i + 1 for i, ch in enumerate(carrier)
             if ch == " " and (i + 1 == len(carrier) or carrier[i + 1] != " ")]
    if not spots:
        return carrier + hidden
    q, r = divmod(len(hidden), len(spots))
    lengths = [q + (i < r) for i in range(len(spots))]
    result, last, offset = [], 0, 0
    for spot, length in zip(spots, lengths):
        result.append(carrier[last:spot])
        result.append(hidden[offset:offset + length])
        last, offset = spot, offset + length
    result.append(carrier[last:])
    return "".join(result)


def encode_text(carrier: str, secret: str, password: str | None = None, *,
                placement: str = "spread") -> str:
    """Hide a UTF-8 secret. 'spread' distributes; 'block' is backward-compatible."""
    if placement not in ("spread", "block"):
        raise TextStegoError("Placement must be 'spread' or 'block'.")
    _check_carrier(carrier)
    if not isinstance(secret, str) or not secret:
        raise TextStegoError("Enter a nonempty secret message.")
    _check_password(password)

    secret_bytes = secret.encode("utf-8")
    if len(secret_bytes) > MAX_SECRET_BYTES:
        raise TextStegoError("Secret must be 65535 UTF-8 bytes or fewer.")

    # Natural text can contain U+200C (e.g. Persian) or U+200D (joined emoji).
    # Preserve those carriers using the original one-block format. For clean
    # carriers, use the distributed format whose decoder reads all symbols.
    spread = placement == "spread" and not any(ch in _HIDDEN for ch in carrier)
    packet = _packet(secret_bytes, password, spread=spread)
    bits = "".join(f"{byte:08b}" for byte in packet)

    if _choose_mode(carrier).startswith("Arabic"):
        hidden = "".join(ARABIC_BIT_SYMBOLS[int(bit)] for bit in bits)
    else:
        hidden = "".join(
            SYMBOLS[int(bits[index:index + 2], 2)]
            for index in range(0, len(bits), 2)
        )

    if spread:
        stego = _spread_after_spaces(carrier, hidden)
    else:
        # Compatibility with carriers containing their own invisible joiners.
        position = insert_position(carrier)
        stego = carrier[:position] + hidden + carrier[position:]
    if remove_hidden_symbols(stego) != carrier or read_packet(stego)[2] != packet:
        # The integrity check below avoids silently returning an undecodable text.
        raise TextStegoError("This text cannot carry a message safely. Please use a different sentence.")
    return stego


def _symbols_to_packet(run: str) -> tuple[str, str, bytes]:
    """Read a sequence of zero-width symbols in its original order."""
    # The English packet headers contain U+200C; Arabic uses only U+200B/U+2060.
    # Only the website's first, older format used U+200D.
    if "‍" in run:
        mode, values, per = "Legacy", [_LEGACY_SYMBOLS.index(ch) if ch in _LEGACY_SYMBOLS else -1 for ch in run], 4
    elif "‌" in run or "⁣" in run:
        mode, values, per = "English", [SYMBOL_TO_VALUE.get(ch, -1) for ch in run], 4
    else:
        mode, values, per = "Arabic", [ARABIC_SYMBOL_TO_BIT.get(ch, -1) for ch in run], 8
    if -1 in values or len(values) % per:
        raise TextStegoError("Hidden message is incomplete or corrupted.")
    width = 8 // per
    bits = "".join(f"{value:0{width}b}" for value in values)
    packet = bytes(int(bits[index:index + 8], 2) for index in range(0, len(bits), 8))
    return mode, run, packet


def read_packet(stego: str) -> tuple[str, str, bytes]:
    """Recover a distributed packet or one-block legacy packet."""
    if not isinstance(stego, str) or not stego:
        raise TextStegoError("Paste or load a stego paragraph first.")
    # The new alphabet excludes U+200D, used by legitimate joined emoji.
    all_symbols = "".join(ch for ch in stego if ch in SYMBOL_TO_VALUE)
    if not all_symbols:
        raise TextStegoError("No hidden message found in this text.")
    # New format: read symbols after *all* spaces, not just the first block.
    try:
        candidate = _symbols_to_packet(all_symbols)
        if candidate[2][:2] in (SPREAD_MAGIC, SPREAD_LOCKED_MAGIC):
            return candidate
    except TextStegoError:
        pass

    # Old messages were a single run; the original carrier may contain its
    # own joiners and we must not treat those as part of the hidden packet.
    run = find_hidden(stego)
    if not run:
        raise TextStegoError("No complete hidden message found in this text.")
    return _symbols_to_packet(run)


def decode_text(stego: str, password: str | None = None) -> str:
    """Recover and validate a secret using only the stego paragraph."""
    if password is not None and not isinstance(password, str):
        raise TextPasswordError("The password must be text.")
    mode, _, packet = read_packet(stego)

    if mode == "Legacy":
        payload = _legacy_payload(packet, password)
    elif packet[:2] in (LOCKED_MAGIC, SPREAD_LOCKED_MAGIC):
        if not password:
            raise TextPasswordError("This message is protected. Enter the password to reveal it.")
        if len(packet) < LOCKED_OVERHEAD_BYTES:
            raise TextStegoError("Hidden message is incomplete or corrupted.")
        header = packet[:2 + SALT_BYTES + NONCE_BYTES]
        salt, nonce = packet[2:2 + SALT_BYTES], packet[2 + SALT_BYTES:len(header)]
        try:
            payload = AESGCM(_key(password, salt)).decrypt(nonce, packet[len(header):], header)
        except InvalidTag:
            raise TextPasswordError("Wrong password, or the text was changed after the message was hidden.") from None
    else:
        if len(packet) < OVERHEAD_BYTES or packet[:2] not in (MAGIC, SPREAD_MAGIC):
            raise TextStegoError("This text does not contain a valid TS stego message.")
        message_length = int.from_bytes(packet[2:4], "big")
        if len(packet) != OVERHEAD_BYTES + message_length:
            raise TextStegoError("Hidden message length does not match; text may have changed.")
        payload = packet[HEADER_BYTES:-CHECKSUM_BYTES]
        found_checksum = int.from_bytes(packet[-CHECKSUM_BYTES:], "big")
        if found_checksum != zlib.crc32(packet[:HEADER_BYTES] + payload):
            raise TextStegoError("Hidden message failed CRC32 check; text was modified.")

    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TextStegoError("Hidden message is not valid UTF-8.") from exc


def _legacy_payload(packet: bytes, password: str | None) -> bytes:
    """The website's first format: ZW, version 1, lock flag, then CRC32 or AES-GCM."""
    if len(packet) < 8 or packet[:2] != b"ZW" or packet[2] != 1 or packet[3] not in (0, 1):
        raise TextStegoError("Hidden message is incomplete or corrupted.")
    if packet[3] == 0:
        body, check = packet[:-4], packet[-4:]
        if zlib.crc32(body).to_bytes(4, "big") != check:
            raise TextStegoError("Hidden message failed CRC32 check; text was modified.")
        return body[4:]
    if not password:
        raise TextPasswordError("This message is protected. Enter the password to reveal it.")
    if len(packet) < 48:
        raise TextStegoError("Hidden message is incomplete or corrupted.")
    try:
        return AESGCM(_key(password, packet[4:20])).decrypt(packet[20:32], packet[32:], packet[:32])
    except InvalidTag:
        raise TextPasswordError("Wrong password, or the text was changed after the message was hidden.") from None


def remove_hidden_symbols(stego: str) -> str:
    """Recover the visible carrier from both current and earlier formats."""
    try:
        _, _, packet = read_packet(stego)
        if packet[:2] in (SPREAD_MAGIC, SPREAD_LOCKED_MAGIC):
            return "".join(ch for ch in stego if ch not in SYMBOL_TO_VALUE)
    except (TextStegoError, TypeError):
        pass
    # Old one-block packets, which may coexist with natural joiners.
    out, last = [], 0
    for start, end in _runs(stego):
        out.append(stego[last:start])
        out.append("".join(ch for ch in stego[start:end] if ch not in _HIDDEN))
        last = end
    out.append(stego[last:])
    return "".join(out)


# The names the Stego Studio website (Member 3) and the Learn tab (Member 4) call.
def hide(cover: str, message: str, password: str | None = None, *,
         placement: str = "spread") -> str:
    return encode_text(cover, message, password, placement=placement)


def reveal(text: str, password: str | None = None) -> str:
    return decode_text(text, password)


strip_hidden = remove_hidden_symbols


def main() -> None:
    print("\n=== ZERO-WIDTH TEXT STEGANOGRAPHY ===")
    print("1 - Encode a secret message")
    print("2 - Decode saved stego_output.txt")
    print("3 - Decode pasted stego text")
    print("4 - Check carrier capacity")
    mode = input("Choose 1, 2, 3, or 4: ").strip()
    path = Path(__file__).resolve().with_name("stego_output.txt")

    try:
        if mode == "1":
            carrier = input("Enter your carrier paragraph: ")
            secret = input("Enter your secret message: ")
            password = input("Password (leave empty for no lock): ") or None
            info = capacity_info(carrier)
            stego = encode_text(carrier, secret, password)
            path.write_text(stego, encoding="utf-8")
            decoded = decode_text(path.read_text(encoding="utf-8"), password)

            print("\n--- ENCODER ---")
            print("Hiding method:", info["mode"])
            print("Locked with a password:", password is not None)
            print("Short carriers work, but longer ones distribute symbols more naturally.")
            print("Maximum secret size:", info["max_secret_bytes"], "UTF-8 bytes")
            print("Secret bytes:", len(secret.encode("utf-8")))
            print("Original text preserved exactly:", remove_hidden_symbols(stego) == carrier)
            print("Saved stego text to:", path)
            print("Stego paragraph (may display differently in some apps):\n", stego)
            print("\n--- SAVED-FILE DECODER TEST ---")
            print("Recovered secret:", decoded)
            print("Match:", decoded == secret)

        elif mode == "2":
            if not path.exists():
                raise ValueError("stego_output.txt does not exist. Encode a message first.")
            password = input("Password (leave empty if not locked): ") or None
            print("\nRecovered secret:", decode_text(path.read_text(encoding="utf-8"), password))

        elif mode == "3":
            stego = input("Paste the exact stego text (including invisible characters): ")
            password = input("Password (leave empty if not locked): ") or None
            print("\nRecovered secret:", decode_text(stego, password))

        elif mode == "4":
            carrier = input("Enter your carrier paragraph: ")
            info = capacity_info(carrier)
            print("\nHiding method:", info["mode"])
            print("Short carriers work, but more spaces mean smaller invisible groups.")
            print("Invisible characters per packet byte:", info["symbols_per_byte"])
            print("Protocol overhead:", info["overhead_bits"], "bits")
            print("Overhead with a password:", info["locked_overhead_bits"], "bits")
            print("Maximum secret:", info["max_secret_bytes"], "UTF-8 bytes")

        else:
            print("Invalid option.")

    except (ValueError, OSError) as exc:
        print("\nERROR:", exc)


if __name__ == "__main__":
    main()
