"""Faits de disponibilité explicitement attribués aux éditeurs."""
import base64
import hashlib
import json
import re


def fingerprint(text):
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest() if text.strip() else ""


def linux_history(text, symbol, names):
    history = text.partition(".SH HISTORY\n")[2].split("\n.SH ", 1)[0]
    # Multi-entry manuals attach the version to a .TP heading.
    if ".TP\n" in history:
        match = re.search(r"(?:^|\n)\.BR " + re.escape(symbol) + r" \(\)\n(Linux [^\n]+)", history)
        version = match[1] if match else ""
    else:
        version = history.strip().split("\n", 1)[0] if names == {symbol} else ""
    if symbol=="epoll_wait" and "To be precise: Linux 2.5.44." in history:
        return "2.5.44"
    # Accept an explicit kernel HISTORY line, never a date inferred from a tarball.
    match = re.fullmatch(r"Linux (\d+(?:\.\d+)+)[,.]?", version)
    return match[1] if match else ""


def win_minimum(blob, symbol):
    source = base64.b64decode(blob["content"]).decode().replace("\r\n", "\n")
    meta = source.split("\n---\n", 1)[0]
    def value(field):
        match = re.search("^"+re.escape(field)+r": *([^\n]*)$", meta, re.M)
        return " ".join(match[1].replace(r"\|","|").split()) if match else ""
    if not value("UID").lower().endswith("."+symbol.lower()):
        raise ValueError("Microsoft Learn UID mismatch: "+symbol)
    facts = {k:value("req."+k) for k in ("target-min-winverclnt","target-min-winversvr","dll","lib")}
    if not all(facts.values()):
        raise ValueError("missing supported target: "+symbol)
    return json.dumps(facts, sort_keys=True, ensure_ascii=False)


def published_abi(text, public_names):
    # The abilist also contains implementation symbols. Require independent public documentation.
    symbols = {}
    for line in text.splitlines():
        record = re.fullmatch(r"(GLIBC_[0-9.]+) (\S+) ([FD])(?: (0x[0-9a-f]+))?", line)
        if record and record[2] in public_names:
            symbols.setdefault(record[2], []).append((record[1],record[3],record[4] or ""))
    return symbols
