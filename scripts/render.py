#!/usr/bin/env python3
"""Render a self-contained interactive globe HTML by inlining GPlates assets."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
A = ROOT / "assets"

SOURCES_HTML = """
<p><b>本版筛选（与 30° 旋转校正版一致）：</b>从完整 24 极汇编（另存为
<code>data/south_china_poles_1000_539_full23.csv</code>）中，<b>寒武纪仅保留 Yang et al. (2004) 的 GS（陡坡寺，广元）极</b>，
其余 8 个寒武纪极全部剔除；<b>剔除 Zhong et al. 的 3 个 Ediacaran 陡山沱极</b>（DST3-1_ZJT、DST3-2_ZJT、DST3-1 new）——
按 Yang, Xiao, Yang, Hu &amp; Jing (in prep.) revised manuscript，它们被判定为三叠—侏罗纪 / 奥陶—志留纪重磁化。
剔除后 Ediacaran 段为空，共保留 <b>13 个极（831.51–510 Ma）</b>。</p>
<p>本汇编遵循一手来源准入原则：每条极均可回溯到同行评议期刊原文（含 DOI）。</p>
<ol style="line-height:1.8">
<li><b>Park et al. (2021)</b>, JGR Solid Earth 126, e2020JB021541, doi:10.1029/2020JB021541 —— Table 3，华南 Tonian 极汇编。对沉积岩极统一施加 f=0.6 倾角浅化矫正；本页对其中 4 个极给出了反算的未矫正版本。</li>
<li><b>Jing et al. (2025)</b>, Geology, doi:10.1130/G53710.1 —— Kaijianqiao 组 792.9±5.5 Ma 极（E–I 矫正 f=0.78，未矫正 VGP 见补充材料）。</li>
<li><b>Tonti-Filippini et al. (2024)</b>, JGR Solid Earth 129, e2023JB027634, doi:10.1029/2023JB027634 —— 老山崖组（Laoshanya Fm，湖南张家坪）LS-C* 极，807.5 Ma。1,057 个定向岩芯、85 m 剖面；两个层间凝灰岩 ID-TIMS 锆石年龄把沉积限定在 809–804 Ma，剖面中部 807.52±0.18 Ma 对应本极。Table 1：C* 组 n=44（MAD≤10° 过滤），Ds/Is=25.4°/74.1°，κ=48.3，α95=3.1°，反转检验为正（B 级）、区域褶皱检验为正。原文未直接列极坐标，本页由 Table 1 倾斜校正方向 + 实测 site（29.970°N/110.732°E）用 Butler (1998) 公式计算 VGP：<b>55.2°N/132.6°E，dp=5.1°/dm=5.6°</b>，与原文 Fig. 12 中 LS-C* (TC) 的图示位置一致。<b>按本页口径取 f=1.0（未做浅化矫正）</b>；原文自评倾向 f=0.8（其 E/I 换算 f=0.81），f=0.8 版本极位于 51.2°N/127.2°E。</li>
<li><b>Zhong et al. (2025)</b>, Global and Planetary Change 255:105113, doi:10.1016/j.gloplacha.2025.105113 —— 本版仅用作 SC07/SC08/SC10 的转引汇编来源（Table 2）；其自身的陡山沱新极已剔除。</li>
<li><b>Zhang et al. (2026)</b>, JGR Solid Earth, doi:10.1029/2026JB035049 —— 本版仅用作 SC19 的转引汇编来源（Table 1）；其余寒武纪极已剔除。</li>
<li><b>Yang et al. (2004)</b>, Earth Planet. Sci. Lett. 220:423–434, doi:10.1016/S0012-821X(04)00053-6 —— 本版唯一保留的寒武纪极（GS，510 Ma，−51.3°N/166.0°E）。</li>
<li><b>Niu et al. (2016)</b>, Geol. Soc. London SP424:11, doi:10.1144/SP424.11 —— 盐边岩墙 824 Ma 极。</li>
<li><b>Fu et al. (2022)</b>, Science Advances 8, eabo2753, doi:10.1126/sciadv.abo2753 —— 梵净山基性岩墙（FJS）831.51±0.32 Ma 极，Table S3：−34.7°N/118.2°E，A95=8.6°；火成岩，仅做构造倾斜校正，无倾角浅化矫正；7 个采点通过 McFadden 褶皱检验（95%）与正面烘烤接触检验。</li>
</ol>
<p><b>倾角浅化矫正处理：</b>共 13 条极。其中 8 条未做倾角浅化矫正（含 Laoshanya 按 f=1.0）；4 条（Xiajiang、Madiyi、Chengjiang、Liantuo 上段）原文采用 f=0.6 矫正，本页用倾斜校正后的平均方向按 tan(I<sub>obs</sub>)=f·tan(I<sub>orig</sub>) 反算为未矫正 VGP（反算结果与 Zhong et al. 2025 发表的下莲沱未矫正极 20.0°N/148.7°E 一致，验证了方法可靠性）；1 条（KJQ）正文仅给 E–I 矫正版，暂用发表值并显著标注。<b>垂直轴旋转改正（构造改正）不属于倾角浅化矫正，予以保留。</b></p>
<p><b>误差范围：</b>11 个极画 A95 95% 置信<b>圆</b>（<code>d3.geoCircle</code>，球面真圆，precision=0.5 → 约 721 点采样，背面自动裁剪）；2 个极（KJQ、Laoshanya）原文未给极的 A95，只给 dp/dm（KJQ 直接给 dp=6.7°/dm=9.1°；Laoshanya 给方向 α95=3.1°，按 Butler (1998) ch.7 换算为 dp=5.1°/dm=5.6°），故按 Butler (1998) ch.7 eq.7.8–7.9 画<b>一个</b> 95% 置信<b>椭圆</b>：dp 为沿 site→pole 大圆的半短轴、dm 为垂直该大圆的半长轴，二者是同一个椭圆的两条半轴，<b>不是两个同心圆</b>。椭圆环由 pyGPlates 球面向量运算生成，并同步生成板块重建坐标。椭圆取向由 site 坐标确定（KJQ 用甘洛县城近似值，Laoshanya 用 Table 1 实测值 29.970°N/110.732°E）。</p>
<p><b>球面几何：</b>全球海岸线与华南板块（plate 602）轮廓由 pyGPlates 1.0 从 Li, Liu &amp; Ernst (2023) 2000–540 Ma 全板块模型重建生成。重建模式下 &gt;540 Ma 的极钳制到 540 Ma 快照（模型下限）。</p>
"""


def load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def main():
    poles = load("poles.json")
    tpl = (HERE / "template.html").read_text(encoding="utf-8")

    meta = {
        "coast_present": load("coastlines_present.json")["fc"],
        "sc_present": load("south_china_present.json")["fc"],
        "coast_recon": {k: v for k, v in load("coastlines_recon.json")["ages"].items()},
        "sc_recon": {k: v for k, v in load("south_china_recon.json")["ages"].items()},
        "sources_html": SOURCES_HTML,
    }
    data = {"poles": poles["poles"], "plate_id": poles["plate_id"]}

    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__META__", json.dumps(meta, ensure_ascii=False, separators=(",", ":")))

    # Inline d3 so the page is fully self-contained and works offline / via file://
    d3_path = A.parent / "vendor" / "d3.v7.min.js"
    if d3_path.exists():
        d3src = d3_path.read_text(encoding="utf-8")
        html = html.replace(
            '<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>',
            "<script>" + d3src + "</script>")

    out = ROOT / "pages" / "south_china_poles_globe.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
