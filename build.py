#!/usr/bin/env python3
"""สร้างหน้าเว็บจาก data/plan.json + content/*.json · หยุดทันทีถ้าพบข้อมูลที่ไม่ควรเผยแพร่
ใช้: python3 build.py [--out _site] [--preview "ข้อความ"]"""
import argparse, json, pathlib, re, sys
from urllib.parse import urlparse
B = pathlib.Path(__file__).parent
OK_HOSTS = ("sharepoint.com", "forms.office.com", "forms.cloud.microsoft", "forms.microsoft.com", "teams.microsoft.com", "crru.ac.th")
BAD = [(r"เฉลย|แนวคำตอบ|answer\s*key", "เฉลย/แนวคำตอบ"), (r"คลังข้อสอบ|ข้อสอบ\s*ชุด\s*[A-Z]", "ข้อสอบ"),
       (r"บทพูดบรรยาย|ฉบับผู้สอน|\(ผู้สอน\)", "เอกสารผู้สอน"), (r"(?<!\d)\d{9,13}(?!\d)", "เลขคล้ายรหัสนักศึกษา/บัตร"),
       (r"(?<!\d)0[689]\d[- ]?\d{3}[- ]?\d{4}(?!\d)", "เบอร์โทร"), (r"[\w.+-]+@[\w-]+\.\w+", "อีเมล")]
def strings(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from strings(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from strings(v, f"{path}[{i}]")
    elif isinstance(o, str): yield path, o
def check(name, o):
    errs = []
    for p, s in strings(o):
        if s.startswith(("http:", "https:")):
            u = urlparse(s); h = u.hostname or ""
            if u.scheme != "https" or not any(h == x or h.endswith("." + x) for x in OK_HOSTS): errs.append(f"{name}{p}: โดเมนไม่อยู่ในรายการอนุญาต ({h})")
            continue
        for rx, why in BAD:
            if re.search(rx, s, re.I): errs.append(f"{name}{p}: พบ{why}: {s[:70]}")
    return errs
def load(p):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e: sys.exit(f"{p.name}: รูปแบบ JSON ผิดที่บรรทัด {e.lineno}")
def main():
    a = argparse.ArgumentParser(); a.add_argument("--out", default="_site"); a.add_argument("--preview", default=""); a = a.parse_args()
    d = load(B/"data/plan.json"); site = load(B/"content/site.json")
    errs = check("plan", d) + check("site", site); codes = set(); feed = [dict(x) for x in site.get("announcements", [])]
    for t in d["terms"]:
        for c in t["courses"]:
            codes.add(c["code"]); f = B/"content"/(c["code"] + ".json")
            if not f.exists(): continue
            x = load(f); errs += check(f.name, x); c.update({k: x[k] for k in ("links", "form_sessions", "announcements", "updated", "updated_by") if k in x})
            feed += [dict(n, code=c["code"]) for n in x.get("announcements", [])]
    if errs: print("ไม่เผยแพร่ พบ", len(errs), "จุด:\n" + "\n".join(errs)); sys.exit(2)
    d["announcements"] = sorted(feed, key=lambda n: n.get("date", ""), reverse=True)[:5]
    d["docs_general"] = site.get("docs_general", ""); d["preview"] = a.preview
    js = json.dumps(d, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", " ")
    body = (B/"template.html").read_text(encoding="utf-8").replace("/*DATA*/", js, 1)
    html = '<!DOCTYPE html>\n<html lang="th"><meta charset="utf-8"><meta name="robots" content="noindex">\n' + body + "\n</html>\n"
    o = pathlib.Path(a.out); o.mkdir(parents=True, exist_ok=True); (o/"index.html").write_text(html, encoding="utf-8"); (o/".nojekyll").touch()
    print(f"OK {len(html)//1024} KB · {len(codes)} วิชา")
if __name__ == "__main__": main()
