#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract South China poles (832-200 Ma) from LOCAL data tables.

Sources (all local, no network / no figure reading):
  B  series 'qr'    : 自建《全球板块古地磁极数据表_1300-200Ma_Q-R筛选.xlsx》
                       sheets 1300-541Ma_前寒武 + 541-200Ma_显生宙,
                       rows whose plate contains "South China" / "Yangtze".
  C  series 'huang' : Huang, B., et al. (2018) Earth-Science Reviews 186, 8-36,
                       Table 1 (South China Block section), read from the local
                       Zotero PDF.  Used only to fill the 385-240 Ma gap that the
                       self-built Q-R table does not cover.

Output: assets/extra_poles.json  (consumed by render_interactive.py)
"""
from __future__ import annotations

import glob
import json
import re
import zipfile
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "assets" / "extra_poles.json"

XLSX = Path(
    "/Users/sachi/WorkBuddy/2026-11-04-23-24-38/output/"
    "全球板块古地磁极数据表_1300-200Ma_Q-R筛选.xlsx"
)
PDF_CANDIDATES = glob.glob(
    "/Users/sachi/Zotero/storage/*/Huang et al. - 2018 - Paleomagnetic constraints*.pdf"
)

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

# Huang et al. (2018) Table 1 uses stage codes rather than numeric ages.
# Approximate mid-stage ages (Ma), ICS 2023 chronostratigraphic boundaries.
# These are NOT direct radiometric ages; they only fix the horizontal position
# of each pole on the palaeolatitude chart.
STAGE_AGE = {
    "Cam2": 505, "O1": 478, "O1-2": 470, "O3": 451,
    "S": 430, "S1-2": 435, "S2-3": 427,
    "D1-2": 400, "D3": 380, "C1": 345,
    "P1": 290, "P2": 265, "P2-T1": 252, "T1": 249, "T2": 240,
    "J1-2": 180, "J3": 155, "K1": 120,
}

# ---------------------------------------------------------------------------
# De-duplication, two passes.
#
# Pass 1 (against the manuscript Table 1 / series A "SC" codes): these Q-R /
# Huang-2018 rows are the SAME pole (same study, same unit, either identical
# coordinates or within the A95 circle) as an SC-coded pole.  Keep the SC pole
# (full provenance, rotation-corrected where applicable) and drop the duplicate.
#
# Pass 2 (B <-> C overlap, 2026-12-10): two Huang-2018 rows are the same pole
# as a row of the self-built Q-R table.  Keep the Q-R row (Q/R grade, sampling
# site, full citation/DOI, more precise age) and drop the Huang row, which only
# carries a stage-code midpoint age.  Both are recorded in the audit trail.
#
# Format: code -> (code kept, reason)
# ---------------------------------------------------------------------------
# NOTE (2026-12-23 weekly sync): the upstream Q-R table gained one new row
# (Madiyi Fm ~820 Ma, Ding et al. 2026 GRL, doi:10.1029/2026GL126003), which
# sorts FIRST by descending age.  All previous Q codes therefore shift by +1.
# The deletion list below was RE-COMPUTED against the new 13-row order; do NOT
# reuse the old Q01-Q06 codes (that would delete the new pole and keep the
# 645 Ma Zhang et al. 2013 duplicate).  Huang-side codes are GPMDB-based and
# do not drift, but their "keep" targets must follow the new Q numbering.
DUPLICATES = {
    "Q02": ("SC03", "下江群 Xiajiang Group，Park et al. (2021)，同为 813 Ma / A95=8.1，角距 9.2°"),
    "Q03": ("SC05", "澄江组 Chengjiang Fm，Jing et al. (2020)，角距 5.3°、年龄差 0.5 Ma"),
    "Q04": ("SC06", "开建桥组 Kaijianqiao Fm，Jing et al. (2025)，坐标完全相同 −2.7/151.1"),
    "Q05": ("SC07", "Guzhang–Anjiang 岩床，Chang et al. (2022)，坐标完全相同 25.6/116.8"),
    "Q06": ("SC08", "莲沱组下段 Liantuo Fm，Jing et al. (2021)，报告坐标完全相同 20.0/148.7"),
    "Q07": ("SC10", "南沱组 Nantuo Fm，同为 Zhang et al. (2013) 系结果，角距 4.6°"),
    "H060": ("SC19", "Yang et al. (2004) 寒武纪第二世泥岩极，坐标完全相同 −51.3/166.0"),
    # --- pass 2: B/C overlap, keep the self-built Q-R table side ---
    "H056": ("Q10", "Han et al. (2015) 川北旺仓宝塔组灰岩：坐标 −45.8/191.3、A95=4.2、451 Ma 与 Q10 完全相同，"
                    "系同一极在 Huang 2018 表 1（6,003,056）中的重复收录；保留自建 Q-R 表 Q10（Q=6、带采样点与 DOI）"),
    "H054": ("Q11", "Opdyke et al. (1987) 原始极（Huang 表 6,003,054）是 Jing et al. (2022) 溶溪组+回星哨组 "
                    "S1M 平均极（28 站点，已含 Opdyke 1987）的组成部分：坐标仅差 0.1°（6.8/195.6 vs 6.8/195.7）；"
                    "保留平均极 Q11（Q=6、A95=4.0、年龄 437 Ma 更精确），删其来源条目以免重复计数"),
}

# Deliberately NOT removed: Q08 (Zhang et al. 2015, Doushantuo M3,
# 580 Ma, 25.9/185.5; formerly Q07 before the 2026-12-23 code shift)
# vs DSTM3 (Jing et al. 2018, 595 Ma, 31.3/169.8)
# -- different studies, angular distance 14.8 deg, palaeolatitude differs
# by 15.4 deg.  Kept and flagged in the page, not silently merged.
#
# Also NOT removed: near neighbours INSIDE series C (e.g. H030/H042 at
# 39.8/216.2, 0.00 deg apart, or H033/H035 at 0.25 deg).  These are separate
# GPMDB records / separate studies listed as distinct rows in Huang et al.
# (2018) Table 1; editing the primary compilation is out of scope.  Poles
# 3-15 deg apart in the same period (Q12/Q13 vs H050-H052, Q08 vs H053/H026,
# Q09 vs H055, Q10 vs H059) are independent results, not duplicates.


def num(s):
    try:
        return float(str(s).strip().replace("−", "-"))
    except Exception:
        return None


def short_author(ref):
    """'Jing, X., Yang, Z., ... (2022). ...' -> 'Jing et al., 2022'."""
    s = (ref or "").strip()
    m = re.match(r"^([A-Z][A-Za-z\-]+),\s+[A-Z]", s)
    if m:
        y = re.search(r"\b(19|20)\d{2}[a-z]?\b", s)
        return f"{m.group(1)} et al., {y.group(0)}" if y else m.group(1)
    m = re.match(r"^([A-Z][A-Za-z\-]+)\s+\(?(?:19|20)\d{2}", s)
    return m.group(1) if m else s.split(",")[0][:32]


def doi_of(ref):
    m = re.search(r"doi:\s*(10\.\d{4,5}/\S+?)(?:[\s,;]|$)", ref or "", re.I)
    if not m:
        m = re.search(r"\b(10\.\d{4,5}/\S+?)(?:[\s,;]|$)", ref or "")
    return m.group(1).rstrip(".)") if m else ""


# ---------------------------------------------------------------- xlsx ----
def read_xlsx():
    z = zipfile.ZipFile(XLSX)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in etree.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(si.xpath(".//m:t/text()", namespaces=NS)))
    wbx = etree.fromstring(z.read("xl/workbook.xml"))
    rels = {e.get("Id"): e.get("Target")
            for e in etree.fromstring(z.read("xl/_rels/workbook.xml.rels"))}

    def cell(c):
        t, v = c.get("t"), c.find("m:v", NS)
        if t == "inlineStr":
            return "".join(c.xpath(".//m:t/text()", namespaces=NS))
        if v is None:
            return ""
        if t == "s":
            return shared[int(v.text)]
        return v.text

    def rows(sheet_name):
        for sh in wbx.xpath(".//m:sheet", namespaces=NS):
            if sh.get("name") == sheet_name:
                tgt = rels[sh.get(RID)].lstrip("/")
                path = tgt if tgt.startswith("xl/") else "xl/" + tgt
                w = etree.fromstring(z.read(path))
                out = []
                for row in w.xpath(".//m:sheetData/m:row", namespaces=NS):
                    out.append({re.match(r"([A-Z]+)", c.get("r")).group(1): cell(c)
                                for c in row.findall("m:c", NS)})
                return out
        raise KeyError(sheet_name)

    return rows


def series_qr(rows):
    out = []
    # --- sheet 1300-541Ma_前寒武 ---
    for r in rows("1300-541Ma_前寒武")[1:]:
        plate = r.get("A", "")
        if "South China" not in plate and "Yangtze" not in plate:
            continue
        age = num(r.get("Y"))
        if age is None or not (200 <= age <= 832):
            continue
        plat, plon = num(r.get("F")), num(r.get("G"))
        if plat is None or plon is None:
            continue
        ref = r.get("AB", "")
        unit = r.get("B", "")
        out.append({
            "age": age, "age_min": num(r.get("Z")), "age_max": num(r.get("AA")),
            "plat": plat, "plon": plon, "a95": num(r.get("H")),
            "slat": num(r.get("D")), "slon": num(r.get("E")),
            "q": r.get("P", ""), "r": r.get("X", ""),
            "unit": unit, "reference": ref, "doi": doi_of(ref),
            "gpmdb": r.get("C", ""), "plate": plate,
            "notes": f"自建 Q-R 表 · 1300–541 Ma 前寒武 sheet；Q={r.get('P','—')} / R={r.get('X','—')}；"
                     f"GPMDB {r.get('C','—')}；采样点 {r.get('D','—')}°N/{r.get('E','—')}°E。{unit}",
            "src_table": "自建 Q-R 表 / 1300-541Ma_前寒武",
        })
    # --- sheet 541-200Ma_显生宙 ---
    for r in rows("541-200Ma_显生宙")[1:]:
        plate = r.get("A", "")
        if "South China" not in plate and "Yangtze" not in plate:
            continue
        age = num(r.get("K"))
        if age is None or not (200 <= age <= 832):
            continue
        plat, plon = num(r.get("F")), num(r.get("G"))
        if plat is None or plon is None:
            continue
        ref, unit, remark = r.get("L", ""), r.get("B", ""), r.get("E", "")
        clat, clon = num(r.get("H")), num(r.get("I"))
        out.append({
            "age": age, "age_min": None, "age_max": None,
            "plat": plat, "plon": plon, "a95": num(r.get("D")),
            "slat": None, "slon": None,
            "q": r.get("C", ""), "r": "",
            "clat": clat, "clon": clon,
            "unit": unit, "reference": ref, "doi": doi_of(ref),
            "gpmdb": "", "plate": plate,
            "notes": f"自建 Q-R 表 · 541–200 Ma 显生宙 sheet；Q={r.get('C','—')}；{remark}。"
                     + (f" 倾角变浅校正后极 {clat}°N/{clon}°E。" if clat is not None else "")
                     + f" {unit}",
            "src_table": "自建 Q-R 表 / 541-200Ma_显生宙",
        })
    out.sort(key=lambda d: -d["age"])
    for i, d in enumerate(out, 1):
        d["code"] = f"Q{i:02d}"
        d["author"] = short_author(d["reference"])
        d["err_mode"] = "circle" if d["a95"] is not None else "none"
        d["inc_corr"] = "见表内备注"
        d["grade"] = f"Q={d['q']}" + (f" / R={d['r']}" if d["r"] else "")
        d["series"] = "qr"
        d.setdefault("clat", None)
        d.setdefault("clon", None)
    return out


# ------------------------------------------------------------- Huang 2018 --
def series_huang():
    if not PDF_CANDIDATES:
        return []
    import fitz
    text = "\n".join(pg.get_text() for pg in fitz.open(PDF_CANDIDATES[0]))
    start = text.find("South China Block (SCB)", 30000)
    seg = text[start:start + 6800]
    lines = [l.strip() for l in seg.split("\n") if l.strip()]
    lines = [l for l in lines if not re.search(
        r"B\. Huang et al\.|Earth-Science Reviews|Table 1 \(continued\)|"
        r"continued on next page|Series No\.", l)]
    blocks = re.split(r"(?=^6,003,\d{3}\*?$)", "\n".join(lines), flags=re.M)
    out = []
    for b in blocks:
        L = [x.strip() for x in b.split("\n") if x.strip()]
        if not L or not re.match(r"^6,003,\d{3}", L[0]):
            continue
        raw_code, stage = L[0], L[1].replace("–", "-").replace("—", "-")
        age = STAGE_AGE.get(stage)
        if age is None or not (200 <= age <= 832):
            continue
        idx = None
        for i, l in enumerate(L[2:], 2):
            if re.fullmatch(r"[−\-\d]+/\s*[−\-\d]+", l):
                idx = i
                break
        if idx is None:
            continue
        try:
            plat = float(L[idx + 1].replace("−", "-"))
            plon = float(L[idx + 2].replace("−", "-"))
            a95raw = L[idx + 3]
            q = L[idx + 4]
            ref = L[idx + 5] if len(L) > idx + 5 else ""
        except Exception:
            continue
        a95 = max((num(x) for x in a95raw.replace("−", "-").split("/") if num(x) is not None),
                  default=None)
        seq = re.search(r"6,003,(\d{3})", raw_code).group(1)
        unit = L[2]
        out.append({
            "code": "H" + seq,
            "unit": f"{stage} · {unit}",
            "age": age, "age_min": None, "age_max": None,
            "plat": plat, "plon": plon, "a95": a95,
            "dp": None, "dm": None, "err_mode": "circle" if a95 else "none",
            "grade": f"Q={q}" + ("（原文带 * 标记）" if "*" in raw_code else ""),
            "reference": ref + " — Huang et al. (2018) Table 1, SCB",
            "author": short_author(ref), "doi": "",
            "table": f"Huang2018 Table 1 / {raw_code}",
            "notes": f"Huang et al. (2018) Earth-Science Reviews 186:8–36 表 1 华南段，原始编号 {raw_code}，"
                     f"时代代码 {stage} 按 ICS 2023 阶段界线取近似中值 {age} Ma（非直接定年）；"
                     f"A95 原文 {a95raw}（dp/dm 取较大值）。{unit}。Q={q}。"
                     "该表为华南 O–T 极的精选汇编，用于补自建 Q-R 表 385 Ma 之后的空档。",
            "inc_corr": "见 Huang et al. (2018) 原文",
            "slat": None, "slon": None, "clat": None, "clon": None,
            "q": q, "r": "", "series": "huang",
        })
    out.sort(key=lambda d: -d["age"])
    return out


def as_pole(d):
    """Normalise to the pole record shape used by the interactive page."""
    return {
        "code": d["code"], "unit": d["unit"], "series": d["series"],
        "age": d["age"], "age_min": d.get("age_min"), "age_max": d.get("age_max"),
        "plat": d["plat"], "plon": d["plon"],
        "a95": d.get("a95"), "dp": d.get("dp"), "dm": d.get("dm"),
        "err_mode": d.get("err_mode", "circle"),
        "grade": d.get("grade", ""), "reference": d.get("reference", ""),
        "author": d.get("author", ""), "doi": d.get("doi", ""),
        "table": d.get("table", d.get("src_table", "")),
        "notes": d.get("notes", ""), "inc_corr": d.get("inc_corr", ""),
        "rot_applied": False, "rot_plat": None, "rot_plon": None,
        "recon_lat": None, "recon_lon": None, "recon_age": None,
        "slat": d.get("slat"), "slon": d.get("slon"),
        "clat": d.get("clat"), "clon": d.get("clon"),
        "q": d.get("q", ""), "r": d.get("r", ""),
    }


def drop_duplicates(items, series_label):
    """Remove rows already represented by an SC-coded pole; return audit trail."""
    kept, removed = [], []
    for d in items:
        if d["code"] in DUPLICATES:
            keep, why = DUPLICATES[d["code"]]
            removed.append({
                "code": d["code"], "series": series_label, "keep": keep, "why": why,
                "age": d["age"], "plat": d["plat"], "plon": d["plon"],
                "a95": d.get("a95"), "reference": d.get("reference", ""),
            })
        else:
            kept.append(d)
    return kept, removed


def main():
    qr_all = series_qr(read_xlsx())
    hu_all = series_huang()
    qr, rm_qr = drop_duplicates(qr_all, "qr")
    hu, rm_hu = drop_duplicates(hu_all, "huang")
    removed = rm_qr + rm_hu
    payload = {
        "qr": [as_pole(d) for d in qr],
        "huang": [as_pole(d) for d in hu],
        "meta": {
            "xlsx": str(XLSX),
            "pdf": PDF_CANDIDATES[0] if PDF_CANDIDATES else "",
            "reference_point": {"lat": 29.58, "lon": 106.56,
                                "note": "自建 Q-R 表 / poles.xlsx Table S4 的克拉通中心参考点"},
            "formula": "sin(lambda)=sin(plat)sin(slat)+cos(plat)cos(slat)cos(plon-slon)",
            "stage_ages": STAGE_AGE,
            "removed_duplicates": removed,
            "kept_but_similar": [
                {"code": "Q08", "compare": "DSTM3",
                 "why": "Zhang et al. (2015) 陡山沱三段 580 Ma / 25.9°N,185.5°E 与 "
                        "Jing et al. (2018) DSTM3 595 Ma / 31.3°N,169.8°E 是不同研究的不同极；"
                        "角距 14.8°、古纬度相差 15.4°，不判为重复，故保留。"
                        "（2026-12-23 上游新增 820 Ma 极后本极编号由 Q07 顺延为 Q08。）"},
                {"code": "H030 / H042 等", "compare": "系列 C 内部近邻",
                 "why": "Huang et al. (2018) 表 1 内若干条目彼此角距 <3°（如 H030 与 H042 同为 39.8/216.2、"
                        "角距 0.00°，H033 与 H035 角距 0.25°），但分属不同 GPMDB 编号 / 不同研究、"
                        "在原文中是彼此独立的行，属一手汇编内容，不在本页去重范围内；"
                        "同期 3–15° 的近邻（Q12/Q13↔H050–H052、Q08↔H053/H026、Q09↔H055、Q10↔H059）"
                        "同样是独立结果，均保留。"}
            ],
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT}")
    print(f"  qr    : {len(qr_all)} -> {len(qr)} poles, ages {min(d['age'] for d in qr):.1f}–{max(d['age'] for d in qr):.1f} Ma")
    print(f"  huang : {len(hu_all)} -> {len(hu)} poles, ages {min(d['age'] for d in hu):.1f}–{max(d['age'] for d in hu):.1f} Ma")
    print(f"  removed {len(removed)} duplicates (pass 1: SC codes; pass 2: B/C overlap):")
    for r in removed:
        print(f"    {r['code']:6s} -> keep {r['keep']:6s} | {r['why']}")
    for d in qr[:3] + hu[:3]:
        print(f"    {d['code']:6s} {d['age']:6.1f} Ma  {d['plat']:7.2f}/{d['plon']:7.2f}  A95={d.get('a95')}  {d['author']}")


if __name__ == "__main__":
    main()
