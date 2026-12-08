#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""天象策展源：日食 / 流星雨，逐条带官方来源与核验日期。

为什么要有这个文件
-------------------
旧的 _source/astronomy-{y}.ics 是手工写的裸清单，没有来源、没有核验记录，
错了也查不出来。2027 象限仪就被写成 1/3（IMO 峰值日是 1/4），
是拿元宝的答案对 NASA/IMO 原文时才发现。

本文件按 conferences.py 的治理口径重建：
  · 每条 A() 记录 date/name/desc/source/url/verified，缺一不可；
  · source 只认权威机构（NASA GSFC / IMO / 香港天文台），不认博客、星座号；
  · date 口径写死：日食取 NASA 年度表的 UT 日（对应当地可见日）；
    流星雨取 IMO 年度日历标出的 Maximum 日，不是「前一夜」，不写区间。
  · verified 是人工拿原文核过的日期；改条目必须同步改 verified。

准入规则（宁可少收，不猜日期）
-----------------------------
  · 日食：环食 / 全食 / 偏食 —— 全球重大，日期确定，收。
  · 月食：只收食分 ≥ 0.5 且中国可见时段的半影月食；食分 < 0.1 的
    （如 2027-07-18 的 0.0014）肉眼不可察觉，不收。
  · 流星雨：只收 IMO 给出确切 Maximum 时刻且 ZHR ≥ 50 的大流星雨。
    区间型 / 无确切峰值的（如宝瓶座 δ 南）不收。
  · 行星冲日 / 大距 / 合月：不收 —— 无「当天必须提醒」的普适价值。

更新机制
--------
  CI 每年 11 月抓 NASA OH{y+1}.html 与 IMO cal{y+1}.pdf，
  用 watch_astronomy.py 与本文件对比日期；有差异只推通知，
  人工核过原文后手动改本文件（天文数据一年一变，机器不直接改源表）。
  URL 模板见 SOURCE_TEMPLATES。

用法：
  from astronomy import rows_for
  for date, name, desc in rows_for(2027): ...
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class A:
    date: str        # YYYY-MM-DD
    name: str
    desc: str        # 面向用户的观测说明
    source: str      # 权威机构 + 出处标题
    url: str         # 官方原文 URL
    verified: str    # 人工核验日期 YYYY-MM-DD


SOURCE_TEMPLATES = {
    "nasa": "https://eclipse.gsfc.nasa.gov/OH/OH{year}.html",
    "imo": "https://www.imo.net/files/data/calendar/cal{year}.pdf",
}

# ---------------------------------------------------------------- 2027
# NASA: https://eclipse.gsfc.nasa.gov/OH/OH2027.html （UT，Espenak & Meeus 星表）
#   Feb 06 16:00 UT 环食，食分 0.92811，中心带 7m51s，南美 + 西非，中国不可见
#   Aug 02 10:07 UT 全食，中心带 6m23s，埃及卢克索一带最长，全食带跨
#          西班牙南部 / 摩洛哥 / 阿尔及利亚 / 突尼斯 / 利比亚 / 埃及 /
#          沙特 / 也门 / 索马里；中国仅西部边缘日落前极浅偏食
#   半影月食 Feb 20（食分 0.9266，北京 2/21 07:13，中国月没带食，
#          香港天文台列为 2027 中国可见两次之一）、Jul 18（0.0014，不收）、
#          Aug 17（0.5456，北京白天，不可见，不收）
# IMO: https://www.imo.net/files/data/calendar/cal2027.pdf
#   象限仪 Maximum Jan 4, 03h25m UT, ZHR 80 (60–200)
#   英仙   Maximum Aug 13, ZHR 110+（满月干扰）
#   双子   Maximum Dec 14 ~20h UT, ZHR 150（满月干扰）
ROWS_2027 = (
    A("2027-01-04", "象限仪流星雨极大",
      "年度第一场大流星雨，极大约 3h25m UT；ZHR 约 80，今年几乎无月光干扰。",
      "IMO 2027 Meteor Shower Calendar", SOURCE_TEMPLATES["imo"].format(year=2027), "2026-12-08"),
    A("2027-02-06", "日环食",
      "环食带穿过智利、阿根廷与西非；中心带最长 7 分 51 秒。中国不可见。",
      "NASA GSFC · Eclipses During 2027", SOURCE_TEMPLATES["nasa"].format(year=2027), "2026-12-08"),
    A("2027-08-02", "日全食",
      "全食带穿过西班牙南部、摩洛哥、埃及等地，埃及卢克索一带最长约 6 分 23 秒，"
      "为 2114 年前陆地上最长的日全食；中国仅西部边缘可见极浅偏食。",
      "NASA GSFC · Eclipses During 2027", SOURCE_TEMPLATES["nasa"].format(year=2027), "2026-12-08"),
    A("2027-08-13", "英仙座流星雨极大",
      "ZHR 约 110，年度最受欢迎的流星雨之一；但今年盈凸月整夜干扰，只能看亮流星。",
      "IMO 2027 Meteor Shower Calendar", SOURCE_TEMPLATES["imo"].format(year=2027), "2026-12-08"),
    A("2027-12-14", "双子座流星雨极大",
      "ZHR 约 150，全年流量最稳的流星雨；但极大当晚正逢满月，观测条件很差。",
      "IMO 2027 Meteor Shower Calendar", SOURCE_TEMPLATES["imo"].format(year=2027), "2026-12-08"),
)

ROWS: dict[int, tuple[A, ...]] = {
    2027: ROWS_2027,
}


def rows_for(year: int) -> list[tuple[str, str, str]]:
    """返回 (date, name, desc_with_source) 三元组。

    desc 末尾按 build.py 约定拼「官方来源：机构（URL）」，
    build.py 会把它拆成网页可点链接 u，面向用户的 x 不含来源串。
    """
    out = []
    for a in ROWS.get(year, ()):
        desc = f"{a.desc}\n官方来源：{a.source}（{a.url}）"
        out.append((a.date, a.name, desc))
    return out


def audit() -> list[str]:
    """自检：字段完整性 + 日期口径 + 来源白名单。CI 与本地都能跑。"""
    errs: list[str] = []
    allowed = ("eclipse.gsfc.nasa.gov", "imo.net", "weather.gov.hk", "pmo.cas.cn")
    for y, rows in ROWS.items():
        seen = set()
        for a in rows:
            if not all((a.date, a.name, a.desc, a.source, a.url, a.verified)):
                errs.append(f"{y} 字段缺失：{a}")
            if not a.date.startswith(f"{y}-"):
                errs.append(f"{y} 日期跨年：{a.date} / {a.name}")
            if not any(h in a.url for h in allowed):
                errs.append(f"{y} 来源不在白名单：{a.url}")
            if a.date in seen:
                errs.append(f"{y} 日期重复：{a.date}")
            seen.add(a.date)
    return errs


if __name__ == "__main__":
    problems = audit()
    if problems:
        for p in problems:
            print("[FAIL]", p)
        raise SystemExit(1)
    for y in sorted(ROWS):
        print(f"{y}: {len(ROWS[y])} 条，来源与日期口径自检通过")
