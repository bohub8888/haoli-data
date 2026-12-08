#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""天象源年度核对器：抓 NASA / IMO 原文，与 astronomy.py 策展源比对。

设计红线（跟 watch_auto.py 一致）：
  · 只推通知，**不自动改源表** —— 天文数据一年一变，日期口径需人工核原文；
  · 只报「策展源里已有条目的日期/类型变化」与「权威源新增的大项」，
    不把星座号、博客的说法当候选；
  · 去重基线 data/astronomy-notified.json 入库，同一差异只推一次；
  · 只在通知发送成功后写基线，失败下次重试；
  · 无 token / 抓不到原文一律静默退出 0，不阻断其它 CI。

用法：
  python watch_astronomy.py                 # 默认核对下一年
  python watch_astronomy.py --year 2028
  python watch_astronomy.py --dry-run       # 只打印，不发信、不写基线
  python watch_astronomy.py --self-test     # 内置样例验证解析与 diff
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "data", "astronomy-notified.json")
UA = "Mozilla/5.0 (compatible; HaoliAstroWatch/1.0; +https://oyster111.top)"


def fetch(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def nasa_eclipses(year: int) -> list[dict]:
    """从 NASA 年度页取日月食：'2027 Feb 06: Annular Solar Eclipse'。"""
    url = f"https://eclipse.gsfc.nasa.gov/OH/OH{year}.html"
    raw = fetch(url)
    out = []
    pat = re.compile(
        r"(\d{4})\s+([A-Z][a-z]{2})\s+(\d{1,2}):\s*"
        r"(Annular|Total|Partial|Hybrid)\s+(Solar|Lunar)\s+Eclipse"
        r"|(\d{4})\s+([A-Z][a-z]{2})\s+(\d{1,2}):\s*"
        r"(Penumbral)\s+Lunar\s+Eclipse",
        re.I,
    )
    months = {m: i + 1 for i, m in enumerate(
        ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
         "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}
    for m in pat.finditer(raw):
        if m.group(1):
            y, mo, d = m.group(1), months.get(m.group(2)), int(m.group(3))
            kind = f"{m.group(4)} {m.group(5)}"
        else:
            y, mo, d = m.group(6), months.get(m.group(7)), int(m.group(8))
            kind = "Penumbral Lunar"
        if not mo or int(y) != year:
            continue
        out.append({"date": f"{y}-{mo:02d}-{d:02d}", "kind": kind})
    return out


def imo_showers(year: int) -> list[dict]:
    """从 IMO 年度日历 PDF 取主流星雨极大日（IAU 编号 → 中文名）。

    PDF 不入库，CI 里 pip install pypdf 后解析；无 pypdf 时静默返回空。
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        print("[astro-watch] 未装 pypdf，跳过 IMO 流星雨核对")
        return []
    import io
    url = f"https://www.imo.net/files/data/calendar/cal{year}.pdf"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        blob = r.read()
    txt = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(blob)).pages)
    # 只取大流量：编号 + 中文名 + Maximum 后紧跟的 'Month D' 或 'Month D, HHh'
    # 名称必须与 astronomy.py 的 name 一致，diff 才命中（策展源用「…极大」）。
    codes = [("010 QUA", "象限仪流星雨极大"), ("006 LYR", "天琴座流星雨极大"),
             ("031 ETA", "宝瓶座η流星雨极大"), ("007 PER", "英仙座流星雨极大"),
             ("008 ORI", "猎户座流星雨极大"), ("013 LEO", "狮子座流星雨极大"),
             ("004 GEM", "双子座流星雨极大"), ("015 URS", "小熊座流星雨极大")]
    months = {m: i + 1 for i, m in enumerate(
        ("January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"))}
    out = []
    for code, zh in codes:
        # 在编号附近找 Maximum 行
        i = txt.find(code)
        if i < 0:
            continue
        seg = txt[i:i + 400]
        m = re.search(r"Maximum:\s*([A-Z][a-z]+)\s+(\d{1,2})", seg)
        if not m or m.group(1) not in months:
            continue
        out.append({"date": f"{year}-{months[m.group(1)]:02d}-{int(m.group(2)):02d}",
                    "kind": zh})
    return out


def diff_curator(year: int, solar: list[dict], showers: list[dict]) -> list[dict]:
    """报两类差异：策展条目日期与原文不符；权威源有但策展源没收录的大项。

    不报策展源有、原文没有的条目 —— 可能是原文抓取失败，
    误报比漏报更打扰。只把明确的日期冲突和大项缺失推给人看。
    """
    sys.path.insert(0, HERE)
    import astronomy
    curated = {a.name: a.date for a in astronomy.ROWS.get(year, ())}
    diffs = []
    for ev in solar + showers:
        label = ev["kind"]
        if label.startswith(("Annular Solar", "Total Solar", "Partial Solar", "Hybrid Solar")):
            zh = {"Annular Solar": "日环食", "Total Solar": "日全食",
                  "Partial Solar": "日偏食", "Hybrid Solar": "日环全食"}[" ".join(label.split()[:2])]
        elif label.startswith("Penumbral Lunar"):
            zh = None  # 半影月食按准入规则多数不收，不作为缺失候选
        else:
            zh = label
        if zh and zh in curated:
            if curated[zh] != ev["date"]:
                diffs.append({"name": zh, "curated": curated[zh], "official": ev["date"],
                              "type": "date_mismatch"})
        elif zh and zh not in curated and zh.endswith("食"):
            diffs.append({"name": zh, "official": ev["date"], "type": "missing"})
    return diffs


def load_state() -> set[str]:
    try:
        with open(STATE, encoding="utf-8") as f:
            return set(json.load(f).get("notified", []))
    except (OSError, ValueError):
        return set()


def save_state(items: set[str]) -> None:
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump({"notified": sorted(items)}, f, ensure_ascii=False, indent=2)


def key(d: dict) -> str:
    return f"{d.get('name')}|{d.get('type')}|{d.get('curated', '')}|{d.get('official', '')}"


def message(year: int, diffs: list[dict]) -> tuple[str, str]:
    title = f"蚝历 · {year} 天象源有 {len(diffs)} 处待核"
    lines = [f"NASA / IMO 原文与 `astronomy.py` 策展源不一致（**机器不改源表，需人工核**）：", ""]
    for d in diffs:
        if d["type"] == "date_mismatch":
            lines.append(f"- **{d['name']}**：策展写 {d['curated']}，官方 {d['official']}")
        else:
            lines.append(f"- **{d['name']}**：官方 {d['official']}，策展源未收录")
    lines += ["", "核完后改 astronomy.py 的日期 + verified 字段，重建即可（不发 APK）。"]
    return title, "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=dt.date.today().year + 1)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        sample = [
            {"date": "2027-01-04", "kind": "象限仪流星雨极大"},
            {"date": "2027-02-06", "kind": "Annular Solar Eclipse"},
            {"date": "2027-08-02", "kind": "Total Solar Eclipse"},
        ]
        d = diff_curator(2027, sample[1:], sample[:1])
        assert not d, f"样例应与策展源一致：{d}"
        bad = [{"date": "2027-01-05", "kind": "象限仪流星雨极大"}]
        d = diff_curator(2027, [], bad)
        assert len(d) == 1 and d[0]["official"] == "2027-01-05", d
        print("[astro-watch] self-test 通过")
        return 0

    try:
        solar = nasa_eclipses(a.year)
    except Exception as e:
        print(f"[astro-watch] NASA 抓取失败，跳过：{e}")
        return 0
    try:
        showers = imo_showers(a.year)
    except Exception as e:
        print(f"[astro-watch] IMO 抓取失败，跳过流星雨：{e}")
        showers = []

    diffs = diff_curator(a.year, solar, showers)
    if not diffs:
        print(f"[astro-watch] {a.year} 策展源与权威源一致")
        return 0

    notified = load_state()
    fresh = [d for d in diffs if key(d) not in notified]
    if not fresh:
        print("[astro-watch] 差异已通知过，跳过")
        return 0

    title, body = message(a.year, fresh)
    if a.dry_run:
        print("[dry-run]", title, "\n", body)
        return 0

    from notify_ingest import send
    if send(title, body):
        save_state(notified | {key(d) for d in fresh})
        print(f"[astro-watch] 已通知 {len(fresh)} 处差异")
    else:
        print("[astro-watch] 通知失败，未写基线，下次重试")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
