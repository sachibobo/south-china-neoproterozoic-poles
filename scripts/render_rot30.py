#!/usr/bin/env python3
"""Render the self-contained 30-degree-rotation-corrected globe HTML."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
A = ROOT / "assets"

SOURCES_HTML = """
<p>本版按用户要求筛选：<b>寒武纪仅保留 Yang et al. (2004) 的 GS（Douposi, Guangyuan）极</b>；
<b>剔除 Zhong et al. 的 3 个 Ediacaran 陡山沱极</b>（DST3-1_ZJT、DST3-2_ZJT、DST3-1 new，
Yang et al. in prep. 认为它们是三叠纪—侏罗纪 / 奥陶纪—志留纪重磁化）。
所有极均保持未经磁倾角浅化矫正的版本。</p>
<ol style="line-height:1.8">
<li><b>Yang, Xiao, Yang, Hu &amp; Jing (in prep.)</b>,
“Ediacaran Paleomagnetic Anomaly in the Three Gorges Area of South China Induced by ~30° Local
Rotation and Remagnetization” —— 三峡地区旋转校正依据；嘉陵江组下三叠统 25.8±6.8° / 25.0±6.3°
顺时针旋转，五渡河断层附近 DST₃₋₁XW 26.1±9.7° / 25.2±9.4°；综合认定黄陵背斜五渡河断层以南
约 30° 顺时针旋转。数据 Zenodo doi:10.5281/zenodo.23415663。</li>
<li><b>Yang et al. (2004)</b>, Earth Planet. Sci. Lett. 220:423–434,
doi:10.1016/S0012-821X(04)00053-6 —— 本版唯一保留的寒武纪极（GS，510 Ma，−51.3°N/166.0°E）。</li>
<li><b>Park et al. (2021)</b>, JGR Solid Earth 126:e2020JB021541, doi:10.1029/2020JB021541 ——
Xiajiang/Madiyi/Chengjiang/Liantuo 上段极；f=0.6 浅化矫正版已反算为未矫正 VGP。</li>
<li><b>Tonti-Filippini et al. (2024)</b>, JGR Solid Earth 129:e2023JB027634, doi:10.1029/2023JB027634 ——
老山崖组（Laoshanya Fm，湖南张家坪）LS-C* 极 807.5 Ma；由 Table 1 倾斜校正方向（Ds/Is=25.4°/74.1°，α95=3.1°，n=44）
与实测 site（29.970°N/110.732°E）计算 VGP = 55.2°N/132.6°E；<b>f=1.0，未做倾角浅化矫正</b>（原文自评倾向 f=0.8）。</li>
<li><b>Fu et al. (2022)</b>, Science Advances 8:eabo2753, doi:10.1126/sciadv.abo2753 ——
梵净山基性岩墙（FJS）831.51 Ma 极；火成岩，无倾角浅化矫正。</li>
<li><b>Niu et al. (2016)</b>, Geol. Soc. London SP424:11, doi:10.1144/SP424.11 ——
盐边岩墙 824 Ma 极。</li>
</ol>
<p><b>旋转校正方法：</b>垂轴旋转只改磁偏角、不改倾角，因此 VGP 绕采样点旋转相同角度、
到采样点的角距守恒。用 pygplates <code>FiniteRotation(Euler=采样点, +30°)</code>（逆时针，
math.radians(30)）作用在 4 个三峡极上；已用方向↔VGP 正反算独立验证：岩石顺时针旋转 30° 后
观测极施加 +30° 精确恢复原始极。欧拉极取 revised manuscript Fig. 1c 的黄陵背斜采样区
30°51′16″N/111°33′52″E；各极精确采样点正文未逐一给出，用区域代表点，属可接受近似
（误差量级 < A95）。</p>
<p><b>误差范围：</b>11 个极画 A95 95% 置信<b>圆</b>（d3.geoCircle 球面真圆，precision=0.5）；
KJQ（SC06）与 Laoshanya（SC24）原文未给极的 A95，只给 dp/dm（KJQ 直接给 dp=6.7°/dm=9.1°；
Laoshanya 给方向 α95=3.1°，按 Butler (1998) 换算为 dp=5.1°/dm=5.6°），各按 Butler (1998) ch.7 eq.7.8–7.9 画
<b>一个</b> 95% 置信<b>椭圆</b>——dp 为沿 site→pole 大圆的半短轴、dm 为垂直该大圆的半长轴，
二者是同一个椭圆的两条半轴，<b>不是两个同心圆</b>。椭圆环由 pyGPlates 球面向量运算生成，
并同步生成报告/重建 × 校正前/校正后四套坐标，切换视角或旋转校正状态时椭圆随极一起走。
取向分别由甘洛县城近似 site 与张家坪实测 site（29.970°N/110.732°E）确定。</p>
<p><b>球面几何：</b>海岸线与华南板块轮廓来自 Li, Liu &amp; Ernst (2023) 2000–540 Ma 全板块模型
（pyGPlates 1.0，plate 602）。</p>
"""


def load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def main():
    poles = load("poles_rot30.json")
    tpl = (HERE / "template_rot30.html").read_text(encoding="utf-8")

    meta = {
        "coast_present": load("coastlines_present.json")["fc"],
        "sc_present": load("south_china_present.json")["fc"],
        "coast_recon": load("coastlines_recon.json")["ages"],
        "sc_recon": load("south_china_recon.json")["ages"],
        "rotation": poles["rotation"],
        "sources_html": SOURCES_HTML,
    }
    data = {"poles": poles["poles"], "plate_id": poles["plate_id"]}
    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__META__", json.dumps(meta, ensure_ascii=False, separators=(",", ":")))

    d3_path = ROOT / "vendor" / "d3.v7.min.js"
    if d3_path.exists():
        d3src = d3_path.read_text(encoding="utf-8")
        html = html.replace('<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>',
                            "<script>" + d3src + "</script>")

    out = ROOT / "pages" / "south_china_poles_globe_rot30.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
