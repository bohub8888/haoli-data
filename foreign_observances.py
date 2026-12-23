#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""外国 / 地区重要节日手工核源库 —— 不进 CN_SOLAR 的那些。

为什么要单独一张表
------------------
CN_SOLAR 是「中国纪念日 / 国际日」总表，被 APK 的 gen_apk_data.py 无条件
写进 cn-YYYY.json（中国内地日历）。外国国庆与地区日放进去会污染中国日历，
所以这些条目走本表：只在 build.py 里手工并进全球池（all/widget/events/ICS），
不进中国日历，也不会被 holidays 库的自动构建覆盖。

准入口径（与 conferences.py / curated.py 一致）
------------------------------------------------
  1. 固定公历日期，可年度复现；
  2. 有可点开的 A 级官方来源（驻华使馆 / 该国政府官网 / 全国性议会官网）；
  3. 只收「名称 + 日期 + 由来一句话」，不写议题性、评价性表述；
  4. 名字写成「地区 · 名称」，App 按「·」拆成类别列 + 名称列；
  5. 港澳台一律写「中国香港 / 中国澳门 / 中国台湾」，绝不作为国家出现。

字段：mmdd / name / desc / source / url / grade / kind / scope
  grade 只写 A（全部逐条核过官方源），channel 统一 C4（国际与权威百科）。
"""

from __future__ import annotations

# 2026-11-30 复盘后清空：三条都属临时扩充，按「白名单 + 不收地区日」的既有设计撤回。
# 空表机制保留：若将来逐条确认要补某外国日，仍走本表（A 级官方源 + 不进中国日历）。
ENTRIES: list[dict] = []

# 2026-12-23 补：holidays 库各国子集只收法定公假，不收「政府设立但不上班」的单国纪念日。
# 这张表按国家中文名补进 build_overseas 的 pairs，因此同一条数据同时进该国分国 ICS、
# 地区合集、全球总表、网站与 App，不进中国日历，也不会像 ENTRIES 那样再并一次造成重复。
# 每项 (月, 日, 显示名, 说明)；说明末尾带官方来源，网页详情可点开。
OVERSEAS_EXTRA: dict[str, list[tuple[int, int, str, str]]] = {
    "印度": [
        (12, 23, "农民节",
         "印度国家农民节（Kisan Diwas），每年 12 月 23 日，纪念印度第五任总理、农民领袖查兰·辛格诞辰。"
         "\n官方来源：https://www.pib.gov.in/PressReleseDetailm.aspx/pib.gov.in/Pressreleaseshare.aspx?PRID=2087003"),
    ],
}


def for_year(y: int) -> list[dict]:
    """按年份物化条目（本表日期固定，逐年不变）。"""
    out = []
    for e in ENTRIES:
        mm, dd = (int(x) for x in e["mmdd"].split("-"))
        row = dict(e)
        row["date"] = f"{y:04d}-{mm:02d}-{dd:02d}"
        out.append(row)
    return out


def validate() -> list[str]:
    """构建期闸门：缺字段、日期格式错、非 A 级来源一律拦下。"""
    errs: list[str] = []
    required = ("mmdd", "name", "desc", "source", "url", "grade", "kind", "scope")
    for e in ENTRIES:
        for k in required:
            if not e.get(k):
                errs.append(f"外国手工条目缺 {k}: {e.get('name', '?')}")
        if e.get("grade") != "A":
            errs.append(f"外国手工条目来源等级非 A: {e.get('name', '?')}")
        if not e.get("url", "").startswith("https://"):
            errs.append(f"外国手工条目 URL 非 https: {e.get('name', '?')}")
        try:
            mm, dd = (int(x) for x in e["mmdd"].split("-"))
            if not (1 <= mm <= 12 and 1 <= dd <= 31):
                raise ValueError
        except (ValueError, KeyError):
            errs.append(f"外国手工条目日期格式错: {e.get('name', '?')}")
    names = [e["name"] for e in ENTRIES]
    if len(names) != len(set(names)):
        errs.append("外国手工条目重名")
    return errs


if __name__ == "__main__":
    errs = validate()
    print(f"外国手工核源库 {len(ENTRIES)} 条，闸门：{'通过' if not errs else errs}")
