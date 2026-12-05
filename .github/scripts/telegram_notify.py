"""Announce newly added posts in the Telegram channel.

A post may set `link: /some/page/` to point the announcement at that page.
Skips posts older than 30 days (e.g. imported archives) and any post with
`telegram: false` in its front matter.
"""
import datetime, html, json, os, re, subprocess, sys, urllib.parse, urllib.request

SITE = "https://pilgrimmoments.github.io"
token, chat = os.environ.get("TG_TOKEN"), os.environ.get("TG_CHAT")
if not token or not chat:
    print("Telegram secrets not set; nothing to do.")
    sys.exit(0)

manual = (os.environ.get("MANUAL_POST") or "").strip()
if manual:
    files = [manual]
else:
    before, after = os.environ.get("BEFORE", ""), os.environ.get("AFTER", "HEAD")
    if not before or set(before) == {"0"}:
        print("No previous commit to compare; skipping.")
        sys.exit(0)
    out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=A", before, after, "--", "_posts"],
                         capture_output=True, text=True, check=True).stdout
    files = [f for f in out.split() if f.endswith((".md", ".markdown", ".html"))]

def front_matter(text):
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    data = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                data[k.strip()] = v.strip().strip('"').strip("'")
    return data

today = datetime.date.today()
for f in files:
    name = os.path.basename(f)
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})-(.+)\.\w+$", name)
    if not m or not os.path.exists(f):
        continue
    fm = front_matter(open(f, encoding="utf-8").read())
    if fm.get("telegram", "").lower() == "false":
        print("skip (telegram: false)", f); continue
    y, mo, d, slug = m.groups()
    if not manual and (today - datetime.date(int(y), int(mo), int(d))).days > 30:
        print("skip (older than 30 days)", f); continue
    url = f"{SITE}/{y}/{mo}/{d}/{slug}/"
    link = fm.get("link", "")
    if link:  # announce another page (e.g. /calling/) instead of the post itself
        url = link if link.startswith("http") else SITE + link
    parts = [f"<b>{html.escape(fm.get('title', slug))}</b>"]
    if fm.get("title_en") and fm.get("title_en") != fm.get("title"):
        parts.append(f"<i>{html.escape(fm['title_en'])}</i>")
    summary = [s for s in (fm.get("summary"), fm.get("summary_en")) if s]
    if summary:
        parts.append("")
        parts += [html.escape(s) for s in summary]
    parts += ["", f'<a href="{url}">阅读全文 · Read more</a>']
    body = urllib.parse.urlencode({"chat_id": chat, "text": "\n".join(parts), "parse_mode": "HTML"}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body)
    with urllib.request.urlopen(req) as r:
        print("sent", f, json.loads(r.read()).get("ok"))
