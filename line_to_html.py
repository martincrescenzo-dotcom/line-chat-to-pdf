#!/usr/bin/env python3
"""Turn a LINE chat history text export (.txt) into printable HTML. Offline, no dependencies.

  python3 line_to_html.py line-chat.txt > chat.html

Reads Japanese and English LINE text exports in UTF-8, with or without a BOM.
Then open the HTML file in a browser and use Print > Save as PDF.
"""
import argparse, datetime, hashlib, html, os, re, sys

BIDI = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
# Whitespace and digits as used by ChatExhibit's JavaScript parser.
WS = r"\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
S = "[" + WS + "]"
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

LINE_DATE = re.compile(r"^([0-9]{4})[/.\-]([0-9]{1,2})[/.\-]([0-9]{1,2})(?:" + S + r"*\(?[^\t0-9]{0,12}\)?)?" + S + r"*$")
# The weekday comes first in this English format, e.g. Fri, 01/05/2024.
LINE_DATE_PREFIX = re.compile(
    r"^(Mon(?:day)?|Tue(?:sday)?|Wed(?:nesday)?|Thu(?:rsday)?|Fri(?:day)?|Sat(?:urday)?|Sun(?:day)?)\.?,?" + S +
    r"+([0-9]{1,2})[/.\-]([0-9]{1,2})[/.\-]([0-9]{4})" + S + r"*$", re.IGNORECASE | re.ASCII)
LINE_MSG = re.compile(
    r"^(午前|午後|AM|PM)?" + S + r"?([0-9]{1,2}):([0-9]{2})" + S + r"?(AM|PM)?\t([^\t]*)(?:\t([\s\S]*))?$",
    re.IGNORECASE)
MEDIA = re.compile(r"^\[(Photo|Sticker|Video|File|Voice message|写真|スタンプ|動画|ファイル|ボイスメッセージ|Album|アルバム)\]$",
                   re.IGNORECASE)


def normalize(text):
    return BIDI.sub("", text.replace("\r\n", "\n").replace("\r", "\n"))


def h24(h, ap):
    if not ap:
        return h
    pm = re.search("p|오후|午後|下午", ap, re.IGNORECASE)
    if pm and h < 12:
        return h + 12
    if not pm and h == 12:
        return 0
    return h


def prefixed_date(m):
    """Read Fri, 01/05/2024 as month/day. Use the weekday to resolve day/month order."""
    weekday = m.group(1)[:3].lower()
    a, b, y = int(m.group(2)), int(m.group(3)), int(m.group(4))
    candidates = [(y, a, b)]
    if a != b:
        candidates.append((y, b, a))
    valid = []
    for c in candidates:
        try:
            d = datetime.date(*c)
        except ValueError:
            continue
        valid.append(c)
        if WEEKDAYS[d.weekday()][:3] == weekday:
            return c
    return valid[0] if valid else candidates[0]


def parse(text):
    out = []
    day = None
    for line in normalize(text).split("\n"):
        dm = LINE_DATE.match(line)
        if dm:
            day = (int(dm.group(1)), int(dm.group(2)), int(dm.group(3)))
            continue
        dp = LINE_DATE_PREFIX.match(line)
        if dp:
            day = prefixed_date(dp)
            continue
        mm = LINE_MSG.match(line) if day is not None else None
        if mm:
            try:
                date = datetime.datetime(day[0], day[1], day[2]) + datetime.timedelta(
                    hours=h24(int(mm.group(2)), mm.group(1) or mm.group(4)), minutes=int(mm.group(3)))
            except (ValueError, OverflowError):
                date = None
            sender, body = mm.group(5), mm.group(6)
            if body is None:
                body, sender = sender, None
            if body.startswith('"'):
                body = body[1:]
            out.append({"date": date, "sender": sender or None, "text": body,
                        "omitted": bool(MEDIA.match(body)), "system": not sender})
        elif out and day is not None and not re.match(r"\[LINE\]|Saved on|保存日時", line):
            if line.endswith('"'):
                line = line[:-1]
            out[-1]["text"] += "\n" + line
    for m in out:
        t = m["text"]
        t = re.sub('"' + S + r"*$", lambda _: "" if t.startswith('"') else '"', t)
        m["text"] = re.sub(r"\n+$", "", t)
    return [m for m in out if m["date"] is not None]


def render(messages, text, name, digest):
    e = html.escape
    lines = normalize(text).split("\n")
    title = next((l[len("[LINE]"):].strip() or l for l in lines[:5] if l.startswith("[LINE]")), "LINE chat")
    saved = next((l for l in lines[:5] if l.startswith(("Saved on", "保存日時"))), "")
    ja = any(l.startswith("保存日時") for l in lines[:5]) or "トーク履歴" in title
    lang = "ja" if ja else "en"
    yield ("<!doctype html><html lang='" + lang + "'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{e(title)}</title><style>body{{font:14px/1.45 system-ui,sans-serif;"
           "max-width:800px;margin:2em auto;padding:0 1em;overflow-wrap:anywhere}"
           ".m{margin:.4em 0;page-break-inside:avoid;break-inside:avoid}.d{color:#666;font-size:12px}.n{font-weight:600}"
           "h2{font-size:16px;border-bottom:1px solid #ddd;padding-bottom:.2em;margin-top:1.5em;break-after:avoid}"
           ".f{color:#666}code{word-break:break-all}footer{margin-top:2em;border-top:1px solid #ddd;padding-top:.5em}"
           "</style></head><body>")
    source_label = "元のファイル" if ja else "Source file"
    yield "<header>"
    yield f"<h1>{e(title)}</h1>"
    yield f"<p class='d'>LINE · {source_label}: {e(name)}<br>SHA-256: <code>{digest}</code>"
    if saved:
        yield f"<br>{e(saved)}"
    yield "</p></header>"
    current = None
    for m in messages:
        d = m["date"]
        if d.date() != current:
            current = d.date()
            if ja:
                label = f"{d.year}/{d.month:02d}/{d.day:02d}（{'月火水木金土日'[d.weekday()]}）"
            else:
                label = f"{d.year:04d}-{d.month:02d}-{d.day:02d} {WEEKDAYS[d.weekday()].capitalize()}"
            yield f"<h2>{label}</h2>"
        time = f"{d.hour:02d}:{d.minute:02d}"
        if m["omitted"]:
            note = "テキストファイルには含まれていません" if ja else "not included in the text export"
            body = f"<span class='f'>{e(m['text'])} ({note})</span>"
        else:
            body = e(m["text"]).replace("\n", "<br>")
        who = f"<span class='n'>{e(m['sender'])}:</span> " if m["sender"] else ""
        css = "m f" if m["system"] else "m"
        yield f"<div class='{css}'><span class='d'>{time}</span> {who}{body}</div>"
    link = "https://martincrescenzo-dotcom.github.io/chatexhibit/line-chat-history-to-pdf/"
    label = "ページ番号付きの証拠用PDFを作成（ChatExhibit）" if ja else "Evidence-ready PDF with cover sheet, page numbers and SHA-256 hash (ChatExhibit)"
    yield f"<footer class='d'><a href='{link}'>{label}</a></footer>"
    return


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="LINE chat history .txt file")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        with open(a.file, "rb") as f:
            blob = f.read()
        text = blob.decode("utf-8-sig")
    except OSError as err:
        sys.exit(f"Could not read {a.file}: {err.strerror}")
    except UnicodeDecodeError:
        sys.exit("This file is not UTF-8. Save it as UTF-8 and try again.")
    messages = parse(text)
    if not messages:
        sys.exit("No LINE messages found. Use the .txt file from LINE's Export chat history or Save chat.")
    name = os.path.basename(a.file.replace("\\", "/"))
    for line in render(messages, text, name, hashlib.sha256(blob).hexdigest()):
        print(line)
    print("</body></html>")


if __name__ == "__main__":
    main()
