# 用法：python3 _tools/build_calling.py 蒙召之路.md calling/index.html  （md 由文档导出为 Markdown）
import re, sys, markdown, html

src = open(sys.argv[1], encoding="utf-8").read()
out_path = sys.argv[2]

# milestones: id, date label, title
M = [
    ("m2014", "2014", "来到普渡"),
    ("m2016", "2016", "受洗 · 第一次呼召"),
    ("m2017", "2017", "被改革"),
    ("m2019a", "2019.1", "母亲离世 · 熔炉"),
    ("m2019b", "2019–2022", "结婚 · 读博 · 属灵之家"),
    ("m2022", "2022–2023", "PRTS · 纽约的一年"),
    ("m2023", "2023", "来到 Albany"),
    ("m2025a", "2025.3", "华人家庭团契"),
    ("m2025b", "2025 下半年", "省察与破碎"),
    ("m202601", "2026.1.6", "确信呼召"),
    ("m202605", "2026.5", "脚一入水"),
    ("m202609", "2026 秋", "两扇门同一天打开"),
    ("m202611", "2026.11", "来到大溪城"),
    ("m2027", "2027 –", "前路"),
]
# section title (###) -> milestone id
SEC = {
    "引言": "m2014",
    "一个不认识神的山东孩子": "m2014",
    "2016年圣诞：第一次呼召": "m2016",
    "被改革：从混乱到根基": "m2017",
    "2019：熔炉": "m2019a",
    "神补回的那笔钱": "m2019a",
    "2019年11月30日：苦难之年的婚礼": "m2019b",
    "普渡博士年间：三个属灵父母之家": "m2019b",
    "为什么是PRTS": "m2022",
    "纽约市的一年：是神的话吸引祂的羊": "m2022",
    "Albany：老基督徒的饥饿": "m2023",
    "神在盟盟身上的工作": "m2023",
    "Albany华人家庭团契": "m2025a",
    "十年的省察": "m2025b",
    "三十岁的第一天：藏起来的伤口": "m2025b",
    "“天黑以前，让我回家”": "m2025b",
    "2025年秋：全然的破产": "m2025b",
    "向下的坐标系": "m2025b",
    "跌倒在磐石上": "m2025b",
    "新年第一天的眼泪": "m2025b",
    "“一点也不可惜”": "m202601",
    "圣灵在哪些方面印证了这个呼召": "m202601",
    "当晚的一条消息": "m202601",
    "退修会上：信心最简单，也最难": "m202601",
    "回头看这两个月": "m202609",
    "搬家前的最后一课": "m202609",
    "盟盟的后半年：再一次被得着": "m202609",
    "一步接一步的印证": "m202611",
    "来到大溪城": "m202611",
    "我们心中的教会": "m2027",
    "在PRTS的这几年，我们的祈求": "m2027",
    "结语": "m2027",
}
PART_DEFAULT = {"四": "m202605", "五": "m202609"}

lines = src.splitlines()
# drop title + byline
body = []
for l in lines:
    if l.startswith("# ") or l.startswith("@"):
        continue
    body.append(l)
text = "\n".join(body)
# drop the intro timeline table (first table)
text = re.sub(r"\n\| 时间 \| 经历 \|\n(\|.*\n)+", "\n", text, count=1)

# split into parts (##) and sections (###)
parts = re.split(r"^## ", text, flags=re.M)
md = markdown.Markdown(extensions=["tables"])
html_parts = []
used = set()
for p in parts:
    if not p.strip():
        continue
    ptitle, _, prest = p.partition("\n")
    ptitle = ptitle.strip()
    secs = re.split(r"^### ", prest, flags=re.M)
    part_key = ptitle[:1]
    chunk = [f'<header class="cp-part"><h2>{html.escape(ptitle)}</h2></header>']
    lead = secs[0].strip()
    first_ms = None
    for s in secs[1:]:
        st, _, _ = s.partition("\n")
        first_ms = SEC.get(st.strip()) or PART_DEFAULT.get(part_key)
        break
    if lead:
        ms = SEC.get(ptitle) or first_ms or PART_DEFAULT.get(part_key)
        chunk.append(f'<section class="cp-sec" data-ms="{ms}">{md.reset().convert(lead)}</section>')
        used.add(ms)
    for s in secs[1:]:
        st, _, srest = s.partition("\n")
        st = st.strip()
        ms = SEC.get(st) or PART_DEFAULT.get(part_key)
        if not ms:
            raise SystemExit("unmapped section: " + st)
        used.add(ms)
        chunk.append(f'<section class="cp-sec" data-ms="{ms}"><h3>{html.escape(st)}</h3>{md.reset().convert(srest.strip())}</section>')
    html_parts.append("\n".join(chunk))

missing = [m[0] for m in M if m[0] not in used]
if missing:
    raise SystemExit("milestones without sections: " + ", ".join(missing))

tl = "\n".join(
    f'<li data-ms="{i}"><a href="#{i}"><span class="cp-date">{html.escape(d)}</span><span class="cp-label">{html.escape(t)}</span></a></li>'
    for i, d, t in M)

page = open(__import__("os").path.join(__import__("os").path.dirname(__file__), "calling_template.html"), encoding="utf-8").read()
page = page.replace("{{TIMELINE}}", tl).replace("{{STORY}}", "\n".join(html_parts))
open(out_path, "w", encoding="utf-8").write(page)
print("ok", len(page))
