#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a standalone, self-contained interactive globe page.

Data source of truth: data/south_china_poles_rot30.csv (already updated:
DSTM3 added and rotated, SC10/Nantuo NOT rotated).  All rotations are computed
live in the browser, so the Euler parameters can be changed by the user.

The generated HTML embeds d3, coastlines and the pole table: no network or
external file is needed to open it.
"""
from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
A = ROOT / "assets"
DATA_DIR = ROOT / "data"
PAGES = ROOT / "pages"

SRC_CSV = DATA_DIR / "south_china_poles_rot30.csv"
EXTRA_JSON = A / "extra_poles.json"          # built by build_extra_poles.py
TEMPLATE = HERE / "template_interactive.html"
OUT = PAGES / "south_china_poles_globe_interactive.html"

# ICS 2023 base of the Triassic / Induan (251.902 Ma, rounded to 251.9).
# User convention: every pole OLDER than the Triassic may have experienced the
# local (Three Gorges / Huangling anticline) vertical-axis rotation, so all of
# them must be offered as *selectable* candidates in the ② panel.  Triassic
# (T1 249 Ma, T2 240 Ma) and younger poles are not offered.
TRIASSIC_BASE = 251.9

# Sampling sites used to orient dp/dm confidence ellipses.  DSTM3 is sampled at
# Jiulongwan (Yichang, Huangling anticline); SC06/SC24 as in build_assets.py.
SITES = {
    "SC06": {"lat": 29.019, "lon": 102.712,
             "note": "四川甘洛县城近似坐标（原文精确 site 在补充材料）"},
    "SC24": {"lat": 29.970, "lon": 110.732,
             "note": "Tonti-Filippini et al. (2024) Table 1 实测 site（湖南张家坪）"},
    "DSTM3": {"lat": 30.8, "lon": 111.2,
              "note": "九龙湾剖面（宜昌，黄陵背斜），与图 1 误差椭圆取向一致"},
}

SOURCES_HTML = """
<p><b>三组数据（全部来自本机，不读图、不上网）</b>：</p>
<ul style="margin:4px 0 10px 18px;padding:0">
<li><b>系列 A · 本稿表 1（__NA__ 极，831.5–510 Ma）</b>：<code>data/south_china_poles_rot30.csv</code>。
已按原始出处逐条核查，含发表坐标、年龄区间、A95 / dp–dm、文献与 DOI。<b>DSTM3 已加入并参与默认 R1（三峡 30°）校正</b>；
<b>南沱组 NT（SC10）不旋转</b>（采样在黄陵背斜旋转域之外）。默认 R1 只勾选 SC02 / SC08 / SC09 / DSTM3，
其余三叠纪之前的极可在 ② 面板的<b>任意旋转组</b>内勾选参与，见下方「多组局部旋转」。</li>
<li><b>系列 B · 自建 Q-R 筛选表（__NB__ 极，__BSPAN__，已去重）</b>：本机
<code>全球板块古地磁极数据表_1300-200Ma_Q-R筛选.xlsx</code> 的「1300-541Ma_前寒武」与
「541-200Ma_显生宙」两个 sheet 中全部 South China / Yangtze 行（Q≥4 或 R≥4），
<b>删去与本稿表 1 的 SC 编号重复的 __NDUP1_QR__ 条</b>后剩余部分。编号保留原表顺序（现为 __QRKEPT__），便于溯源。
前寒武源为 Evans et al. (2021) Table 19.1，显生宙源为 Torsvik et al. (2012) Table 1；
上一轮新增的 Q01（马底驿组 ~820 Ma）来自 Ding et al. (2026) <i>Geophysical Research Letters</i> 53, e2026GL126003,
doi:10.1029/2026GL126003，Q=7 / R=7，新增行按年龄降序排在首位，故其后 Q 编号整体顺延一位；
本轮补入的 __QRNEW__ 为峨眉山玄武岩极（详见下段），年龄 ~260 Ma 排在编号末尾，未引起原有 Q 编号漂移。</li>
<li><b>系列 C · Huang et al. (2018) 表 1 华南段（__NC__ 极，505–240 Ma，已去重）</b>：本机 Zotero 全文 PDF
（<i>Earth-Science Reviews</i> 186: 8–36）中的古地磁极表，用于补自建 Q-R 表在 385 Ma 之后的空档，
覆盖奥陶—三叠纪；已删去与 SC19 完全重复的 H060，以及与自建 Q-R 表完全重叠的 H056、H054（见下去重清单）。
该表用时代代码，横轴年龄按 ICS 2023 阶段界线取近似中值（<b>非直接定年</b>）；
A95 原文为 dp/dm 时取较大值；原文带 * 标记的极仍列出、未做二次剔除，正式 APWP 请按原文 Q 值自行筛选。</li>
</ul>
<p><b>本轮补充 · 峨眉山玄武岩（Emeishan basalts）极（__QRNEW__，~260 Ma）</b>：按「先扫本地」顺序核查 IMA 知识库
<i>Foun&amp;FronofPlanetSci</i> 与本机 Zotero 后，补入 3 条可逐项溯源的一手结果：
<b>Q14</b> 都格 (Duge) 剖面正极性高温 ChRM 平均极 43.7°N/222.5°E（A95=2.0°，19 站点/122 样品，正褶皱检验 + 双极性，
Huang &amp; Opdyke 1998 <i>EPSL</i> 163:1-14，doi:10.1016/S0012-821X(98)00169-1，Q=7）；
<b>Q15</b> ELIP 六有效剖面剔除短时 PSV 后的综合平均极 53.3°N/242.9°E
（Xu et al. 2018 <i>JGR Solid Earth</i> 123:2597-2617，doi:10.1002/2017JB014757，Q=6；
<b>原文未给该平均极的 A95，按「核不到不写」留空、页面不画误差圈</b>）；
<b>Q16</b> 峨边 (Ebian) 剖面区域汇编极 60.2°N/248.8°E（A95=4.4°，
Ali et al. 2002 <i>JGS</i> 159:21-29，doi:10.1144/0016-764901086；数值取自 Zheng et al. 2010 <i>G3</i> 11,
doi:10.1029/2010GC003267 表 3，Q=5）。年龄 ~260 Ma 依据 ELIP U-Pb 定年
（Huang et al. 2022 <i>Geology</i> 50:1083-1087，doi:10.1130/G50183.1）。
<b>未收录</b>：Huang et al. (2018) 高纬簇平均极 53.8°N/248.1°E（A95=4.3°，系已收录 H043–H048 的二次平均，收录会重复计数）；
Liu et al. (2021) <i>Front. Earth Sci.</i> 8:590939，doi:10.3389/feart.2020.590939 的 77.1°N/240.0°E（A95=7.4°）为<b>重磁化极</b>、非二叠纪原生极；
巧家 (Qiaojia) 57.4°N/286.7°E（A95=6.0°，Liu &amp; Zhu 2009，doi:10.1016/S1872-5791(08)60082-2）缺可核的场检验、
与高纬主簇相差约 35° 而构造相干性存疑，Q 无法论证 ≥4；
Zheng et al. (2010) 本文 Luomapu / Gongmushan 单剖面极经 Xu et al. (2018) 判定 PSV 未充分平均，亦不收录。
另需注明：<b>Huang et al. (2018) 把峨眉山极的低纬簇（含 Q14）判为「可能受局部旋转和/或次生磁化污染」</b>，
只接受高纬簇 6,003,043–048 作晚二叠世代表极；本表按 Q≥4 门槛收录 Q14 并在其备注显式标注该分歧，
系列 C 已有的 6 条 P2 Basalt 极（H043–H048）正是该文认可的高纬簇。</p>
<p><b>去重（两轮，按用户要求）</b>：共删除 <b>__NDUP__ 条</b>，避免古纬度曲线上重复计数。
第一轮 __NDUP1__ 条与本稿表 1 的 SC 编号是同一研究的同一（或同一 A95 圈内的）极，保留 SC 编号为权威；
第二轮清理 <b>B/C 之间完全重叠的 __NDUP2__ 条</b>（H056→Q10、H054→Q11），保留自建 Q-R 表侧 ——
它有 Q/R 评级、采样点、完整出处与更精确年龄，而 Huang 表只给时代代码中值年龄。清单如下：</p>
<ul style="margin:4px 0 10px 18px;padding:0">__DUPLICATE_ROWS__</ul>
<p>另有 <b>Q08</b>（Zhang et al. 2015，陡山沱三段，580 Ma，25.9°N/185.5°E；上游新增 820 Ma 极前编号为 Q07）与 <b>DSTM3</b>
（Jing et al. 2018，595 Ma，31.3°N/169.8°E）虽同为陡山沱三段，但属不同研究的不同结果：角距 14.8°、
默认参数下古纬度相差 15.4°（21.5°N vs 36.9°N），<b>不判为重复、予以保留</b>。
B/C 之间其余 3–15° 的近邻（Q10↔H059、Q12/Q13↔H050–H052、Q08↔H053/H026、Q09↔H055），
以及系列 C 内部若干 &lt;3° 的近邻（如 H030↔H042 坐标完全相同，但分属不同 GPMDB 编号与不同研究，
是 Huang 原文中彼此独立的行），均为同期的独立结果或一手汇编的独立条目，<b>不判为重复、按原样保留</b>，
不擅自改动别人的汇编表。</p>
<p><b>极性与南半球约定（本轮按用户要求）</b>：<b>寒武纪底界 538.8 Ma 之前的 __NPRECAM__ 个极统一取对跖极</b>
（antipode：plat → −plat，plon → plon+180°）。古地磁极有正/反双极性，对跖极是同一组方向数据的等效表示；
由于 cos <i>p</i> 整体变号，古纬度 <b>λ 精确变号</b>。这 __NPRECAM__ 个极在原报告极性下算出的参考点古纬度
全部为北纬（21.5°–80.1°N，新极 Q01 为 58.6°N），按「寒武纪之前华南位于南半球」的解释统一改选相反极性，
于是前寒武段全部落到<b>南纬</b>；寒武纪及以后（含 SC19、__QPOST__、全部 C 系列）<b>保持原报告极性不变</b>。
① 面板的「寒武纪前统一南半球」开关可关闭，回到原报告极性对照。</p>
<p><b>极性与旋转的相容性</b>：对跖变换 v → −v 与任何罗德里格刚体旋转可交换（R(−v) = −R(v)），
因此各组局部旋转、自定义板块旋转、Li 2023 重建基准、A95 圆 / dp–dm 椭圆、前后对比连线
全部按同一极性链条实时重算；单组默认参数下与 CSV 的 ROT30 坐标（同样取对跖）仍吻合到 0.001° 以内。
表中「发表 PLAT/PLON」列始终保留原报告坐标，「极性」列标明当前采用的是对跖还是原报告。
极性开关按默认参考点确定，改变参考点不会自动切换极性。</p>
<p><b>古纬度算法</b>：古地磁极与参考点的角距 <i>p</i> 满足
cos <i>p</i> = sin <i>plat</i>·sin <i>slat</i> + cos <i>plat</i>·cos <i>slat</i>·cos(<i>plon</i>−<i>slon</i>)，
古纬度 λ = 90° − <i>p</i>，即 <b>sin λ = cos <i>p</i></b>。参考点默认
<b>29.58°N / 106.56°E</b>（自建 Q-R 表与 poles.xlsx Table S4 的克拉通中心参考点），可在曲线面板里改。
误差棒取该极的 A95（或 dm）：极沿「参考点→极」大圆方向移动 A95 时，λ 一阶变化 ±A95，垂直方向不改变 λ。
曲线按<b>当前各组参数与当前极性下的极坐标</b>实时重算 —— 改某组局部旋转只影响该组<b>勾选的极</b>（一个极可属多个组，按 R1→R2… 叠加），改板块旋转则三组全部跟着变。</p>
<p><b>多组局部旋转（本轮按用户要求）</b>：不是所有极都经历同一种旋转，因此 ② 面板支持<b>多个独立的旋转组</b>，
每组有自己的名称、颜色、Euler 极、角度与参与极集合。<b>不同的极可分配不同组，各组结果按组色同时画在球面上</b>；
球面左上角列出各组参数并标出各组 Euler 轴（⊕ 十字圈），极点、误差圈与古纬度曲线点描边同步按组着色。
一个极若被多组勾选，则按 <b>R1 → R2 → …</b> 顺序依次叠加（罗德里格复合），球面用虚线外环标出、前后对比连线按各段组色分步绘制。
每组都可从<b>三叠纪之前的全部 __NPRE__ 个极</b>（A __NPRE_A__ + B __NPRE_B__ + C __NPRE_C__，≥ 251.9 Ma，ICS 2023 印度阶底界）中勾选；
明确属三叠纪的 __NTRI__ 个极（T1 249 Ma 的 H028–H035、T2 240 Ma 的 H020–H027）不列入。
<b>默认仍只有 R1（论文 30°）单组、勾选 __NDEF__ 个极</b>（SC02 / SC08 / SC09 / DSTM3），NT（SC10）默认不勾；
新增组角度默认为 0、极集为空，不会改变任何坐标，需自行设参数与勾选。
这只是<b>敏感性检验工具</b>：B / C 系列来自全华南不同剖面，并不都位于三峡旋转域内，把它们纳入某组旋转不代表认为它们确实发生过该旋转，正式 APWP 仍需按各剖面的构造位置逐一判断。
CSV / JSON 导出含每组完整 Euler 参数与极集，以及每个极的组链和各段位移，可完全复现。</p>
<p><b>数据覆盖与空档</b>：两轮去重后共 <b>__NTOTAL__ 个极</b>（A __NA__ + B __NB__ + C __NC__），覆盖 <b>831.5–240 Ma</b>；横轴画到 200 Ma，
其中 <b>240–200 Ma 没有达标极</b>（自建 Q-R 表华南最年轻极 __BYOUNGEST__ Ma，Huang 2018 表 1 最年轻极 ~240 Ma 中三叠世），
该段图上留空并标注，不插值、不补造数据。前寒武段（≥538.8 Ma）共 __NPRECAM__ 极，全部按上述约定置于南半球。</p>
<p><b>旋转方法</b>：垂轴旋转只改磁偏角、不改倾角，VGP 绕采样点旋转相同角度、到采样点的角距守恒。
采用罗德里格（Rodrigues）球面刚体旋转，正角 = 从球外看逆时针；默认 R1 的欧拉极
30.854°N / 111.564°E（Yang et al. in prep. Fig. 1c），角度 +30°。
用该公式重算 4 个极的校正后坐标，与 CSV 中 ROT30_PLAT/PLONG 逐点吻合到 0.001° 以内。
多组时按数组顺序把各旋转依次作用在前一组的结果上（不交换、不求平均），几何上是球面刚体旋转的复合。</p>
<p><b>误差范围</b>：有 A95 者画 95% 置信<b>圆</b>（d3.geoCircle 球面真圆）；
同时给出 dp/dm 的极（SC06、SC24、DSTM3）画<b>一个</b> 95% 置信<b>椭圆</b>，
dp 沿 site→pole 大圆、dm 垂直该大圆（Butler 1998, ch.7 eq.7.8–7.9）。误差圈随极一起做同样的旋转变换。</p>
<p><b>板块重建</b>：「坐标基准」可切到 Li, Liu &amp; Ernst (2023) <i>Earth-Science Reviews</i> 238:104336
全板块模型（90E 情景，plate 602）的预计算重建坐标（模型下限 540 Ma，更老的极钳制在 540 Ma 快照）；
DSTM3 与 B/C 系列无预计算快照，切到该基准时保留报告坐标。
「自定义板块旋转」是用户给的 Euler 极与角度，叠加在局部校正之后，作用于<b>全部极</b>。</p>
<p><b>变换顺序</b>：发表 / 重建基准坐标 → ② 各组局部旋转（R1→R2…，仅各组勾选的极）→ 用户自定义板块旋转（全部极）。
「校正前」位置用同一链条但跳过所有局部旋转；多组时前后对比连线按各段组色分步绘制，每段为该次旋转前后的球面大圆。</p>
<p><b>底图</b>：现代海岸线与华南板块轮廓来自 Li et al. (2023) 模型；按年龄快照的海岸线仅作背景参考。</p>
<p><b>⑤ 用户自定义极（本轮新增）</b>：页面提供「添加我的古地磁极」面板，可逐条填写、批量粘贴 CSV、导入 / 导出 JSON。
用户极在浏览器内被规范化成与内置极<b>完全相同的对象结构</b>（多一个 <code>__custom</code> 标记与 D 系列颜色），
因此自动参与<b>全部</b>现有操作：球面投影、A95 圆 / dp–dm 椭圆、任意多个旋转组（≥251.9 Ma 者自动进入每组 D 候选、
可多组叠加）、寒武纪前对跖极性、板块旋转、误差棒、古纬度曲线、表格排序、悬停与详情、统计计数，
以及 SVG / PNG / CSV / JSON 全部下载。导出的 CSV / JSON 以 <code>data_origin = user</code> 标记用户极，
JSON 另附可再次导入的原始记录 <code>user_poles</code>。年龄需在 200–832 Ma（古纬度横轴绘图域），
PLON 归一到 0–360°；切到 Li 2023 重建基准时，自定义极按 DSTM3 / B / C 的同样规则保留发表坐标（无预计算快照）。
<b>自定义数据只保存在本机浏览器 localStorage</b>，不上传、不写入本仓库的内置数据集；「全部参数恢复默认」不会删除它们
（但会恢复默认 R1 单组，各组里对自定义极的勾选需重新勾）。⑤ 面板可编辑、删除、定位、清空，清空需二次确认。</p>
<p><b>⑥ 逐极显示选择（本轮新增）</b>：① 的「数据系列」只能整系列开关，⑥ 进一步允许<b>逐个勾选具体要显示的极</b>（按 A / B / C / D 分组列出全部内置极与用户新加的极）。
提供搜索（编号 / 岩石单元 / 作者 / 文献）、全部显示、全部隐藏、反选、只看选中、按系列全选 / 全不选、对搜索结果批量选中 / 隐藏、只看论文默认 4 极，以及每项的「◎」球面定位。
勾选经统一的 <code>poleOn()</code> 闸门作用于<b>球面极、误差圈、前后对比连线、古纬度曲线、数据表、统计、详情与全部下载</b>（球面 SVG / PNG、当前极 CSV / JSON、古纬度 SVG / PNG / CSV），
未勾选的极不会出现在任何图件或导出文件里；<b>但坐标与旋转计算完全不过滤</b>——② 各组 Euler 参数与参与极集、③ 板块旋转、极性约定与古纬度公式仍对全部极照常计算，
隐藏某个极不会改变其余任何极的坐标。① 系列关闭时该系列即使勾选也不显示（分组标题标红）。选择保存在浏览器 localStorage，刷新保留；新增 / 导入的自定义极默认显示，删除时自动清理；
「全部参数恢复默认」恢复全选。JSON 导出新增 <code>displayed_pole_codes</code> / <code>hidden_pole_codes</code> / <code>series_switches</code>，可完全复现当前可见集。
全部极都不勾选时，图件与数据表为空，点击 CSV 类下载会给出提示而不是报错。</p>
<p><b>面板默认折叠（页面布局）</b>：①–⑦ 七块参数面板、本数据表与「来源与数据处理」<b>默认全部折叠</b>，只保留球面图与古纬度演化图常显，避免参数区把图件挤到屏幕下方。点击面板标题行即可展开修改，再点收起；顶部工具条另有「展开全部面板 / 折叠全部面板 / 跳到球面图」。折叠是<b>纯 CSS 可见性</b>：所有控件、表格行、d3 绑定与导出逻辑仍在 DOM 中照常运行，坐标、古纬度、着色与 __NTOTAL__ 极基线<b>逐位不受影响</b>。每个折叠标题右侧有实时徽标（显示极数 / 旋转组数 / 板块旋转状态 / 下载数 / 我的极数 / ⑥ 已选数 / 表格行数等），不展开也能读到当前状态；折叠状态存本机浏览器 <code>localStorage</code>（键 <code>sc_fold_state_v1</code>），刷新保留。跨面板按钮（①「去 ⑥ 挑极」、④「＋ 添加我的极数据」）会自动展开目标面板；当 ⑤ / ⑥ 折叠时面板内的反馈消息会同步镜像到页面右上角提示条并自动展开该面板，避免提示被藏起来。</p>
<p><b>⑦ 投影方式与视角（本轮新增）</b>：页面可在 <b>16 种地图投影</b>间切换，分三组——
① 球面 / 方位：正交球面（论文默认）、球极平面、心射 / 日晷、兰勃特等积方位、方位等距；
② 圆柱 / 伪圆柱 / 全球：墨卡托、UTM / 高斯–克吕格（横轴墨卡托）、等距圆柱、摩尔魏德、罗宾逊、温克尔三重、自然地球、等积地球；
③ 圆锥：兰勃特等角圆锥、阿尔伯斯等积圆锥、等距圆锥（标准纬线 φ1 / φ2 可调，默认 25°N / 47°N）。
其中 13 种为内联 d3 v7.9.2 自带；<b>摩尔魏德、罗宾逊、温克尔三重</b>属 d3-geo-projection 扩展，本机无该库且不使用网络，
故按标准闭式 / 5° 系数表自行实现并用 <code>d3.geoProjection(raw)</code> 包装（含解析 / 牛顿法 invert）。
三者已与<b>本机 PROJ（pyproj 3.7.2，<code>+proj=moll / robin / wintri</code>）逐点比对</b>：归一化 x、y 一致到 1e-6 以内，raw.invert 往返到约 1e-15，不引入任何外部依赖。
视角控件包括中心经度、中心纬度、缩放倍率、5 个预设视角（当前投影默认 / 现代华南 125°E,10°N / 本初子午线 / 北极 / 南极）与圆锥标准纬线；
拖动图件、滚轮缩放、点击表格行定位、自动旋转对所有投影同样有效。
球面与半球投影用 <code>rotate([−lon, −lat])</code> 把指定点转到投影中心；平面、圆盘与圆锥投影用 <code>rotate([−lon, 0])</code> 只改中央经线（<b>不倾斜地图</b>），再平移使指定点位于画布中心。
<b>投影只改变图件与 SVG / PNG 导出</b>：极的 PLAT/PLON、古纬度、A95 圆 / dp–dm 椭圆的球面半径、② 各组旋转、③ 板块旋转、表格、CSV 与古纬度 CSV 均<b>完全不随投影改变</b>（坐标计算与投影解耦）；
JSON 导出的 <code>parameters.projection</code> 记录当前投影、视角、rotate / scale / clip / parallels，可完全复现当前图件。
默认仍是<b>正交球面 · 280°E / 10°S</b>，__NTOTAL__ 极基线逐位不变；投影与视角为运行时状态，刷新回到默认正交视图（与 ② 旋转组一致），不写入仓库静态数据。</p>
<p><b>⑧ 绘制圆弧：大圆弧 / 小圆弧（可保存多条）</b>：面板可把大圆或小圆画在球面上，用于把若干极点归并到同一条大圆 / 小圆上检验（例如 VGP 是否落在同一大圆或同一磁余纬小圆上）。拟合好一条后点「＋ 保存当前弧」即固定到已保存列表并自动清空所选极，随后可勾选新数据点、或改类型 / 定义方式 / 中心点等参数继续拟合下一条；<b>多条弧按色并列显示</b>（橙色阴影仍统一表示 ±1σ 误差带），每条可单独显示 / 隐藏、载入编辑、删除，也可一键清空全部。所有已保存弧都用各自所选极的当前显示坐标<b>独立实时重拟合</b>，改 ②③ 旋转参数时逐条同步移动，σ、中心、半径与逐极残差在列表中都是当前坐标系下的实时值。<br>
<b>大圆</b>：「通过所选极拟合」取过所选极的最小二乘大圆 —— 法向量 c 为 Σ p·pᵀ 的最小特征向量（≥2 个极；中心取北半球一端，c 与 −c 等价）；「给出中心点」中中心点即大圆的极（距大圆上任一点 90°），所选极只用于显示带符号离面角 asin(p·c) 的诊断；新增<b>「给定圆上一点 + 极」</b>：不必给中心，只给大圆必须经过的一个坐标点 P，大圆法向量被约束在 P 的垂直平面内（c·P = 0），取该二维子空间的正交基 (e₁, e₂)，把所选极投影为 (uᵢ, vᵢ) = (pᵢ·e₁, pᵢ·e₂)，对 2×2 散布矩阵 Σ[u,v]ᵀ[u,v] 取<b>最小特征向量</b>得 c（约束最小二乘）。仅 1 个极时矩阵秩 1、λ_min = 0，c = unit(P × q)，即过 P 与该极的唯一大圆；多极时给出带符号离面残差与 ±1σ 带，各向同性（λ_max ≈ λ_min，或极与 P 重合 / 互为对跖）时方向不唯一并给出提示。<br>
<b>小圆</b>：「通过所选极拟合」取过所选极的最小二乘平面 n·x = d 截球（≥3 个极；n 为去心散布矩阵的最小特征向量，d = n·均值，半径 ρ = arccos d，中心与半径同时拟合；2 个点可有无穷多个小圆）；「给出中心点」= 再选 ≥1 个极定半径，半径 = 所选极到中心的平均角距。新增<b>「小圆半径口径」</b>：球面小圆 (c, ρ) 与 (−c, 180°−ρ) 是同一条弧，自由拟合默认把 d 取正、即近中心 ρ ≤ 90°；切到「r ≥ 90°（对跖中心）」后改以对跖中心表述，半径变为 180°−ρ ≥ 90°，弧线与 ±1σ 误差带几何完全不变，仅中心标记、半径数值、方位区间与逐极残差符号改变（「给出中心点」模式下显示的中心可能取给定中心的对跖点）。切换口径时面板内给出明确提示（含口径、半径与中心的变化）并短暂高亮弧线，⑧ 面板折叠时提示镜像到右上角提示条并自动展开；若对跖中心落在当前视图背面，中心十字不显示，图上标签注明「中心在背面」——弧线看不出变化并非未生效，而是两种口径本就是同一条小圆。<br>
<b>误差范围</b>：参与拟合 / 定半径的极 ≥2 个且残差不为 0 时画 <b>±1σ 误差带</b>（橙色阴影 + 两条虚线边界）：σ = 残差均方根，大圆取带符号离面角 asin(p·c)，小圆取角距 − 半径（自由拟合用离面角差 asin(p·c) − asin(d)，与角距差等价）；残差为 0（如大圆仅 2 个极）或单极时不画。面板逐极列出残差。<br>
<b>拟合坐标系</b>：用<b>当前图上显示的极坐标</b>（基准 / ② 各旋转组 / ③ 板块旋转 / 极性约定之后，与球面极点位置一致）实时重拟合，改旋转参数圆弧随所选极一起移动；⑥ 隐藏的极若在 ⑧ 中勾选仍参与拟合（面板注明数量）。
弧段默认覆盖所选极的最小方位角区间、两端各外延 10°；勾「画整圆」或没有可用极时画闭合整圆。
圆弧<b>只影响图件与 SVG / PNG / JSON</b>（<code>parameters.user_arc</code> 现为<b>数组、每条弧一个记录</b>，逐条含名称 / 颜色 / 类型 / 定义方式 / 中心 / 圆上一点（<code>anchor_point_lat</code> / <code>anchor_point_lon</code>，仅新定义方式）/ 半径 / <code>radius_convention</code> 半径口径 / σ / RMS / 逐极残差 / 方位区间，无弧时为空数组），<b>不改变任何极坐标、古纬度、旋转组、表格与 CSV</b>；定义存本机浏览器 localStorage（当前未保存草稿 <code>sc_user_arc_v1</code>、已保存弧列表 <code>sc_user_arcs_v1</code>；旧版单弧草稿在首次载入时若为有效弧会自动迁移为「弧 1」），<b>不写入仓库任何静态数据文件</b>；可用「清除当前定义」「清空所选」或「清空全部圆弧」管理。</p>
"""


def num(s):
    s = (s or "").strip()
    if not s or s == "-":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def paleolat_deg(plat, plon, site=(29.58, 106.56)):
    """Reference-point palaeolatitude from a VGP (Butler 1998, eq. 7.8)."""
    p, l = math.radians(plat), math.radians(plon)
    s, o = math.radians(site[0]), math.radians(site[1])
    v = math.sin(p) * math.sin(s) + math.cos(p) * math.cos(s) * math.cos(l - o)
    return math.degrees(math.asin(max(-1.0, min(1.0, v))))


def author_year(ref):
    """Short author label for map labels: 'Jing et al., 2018'."""
    m = re.match(
        r"^([A-Z][A-Za-z\-]+(?:\s*(?:&|and)\s*[A-Z][A-Za-z\-]+)?"
        r"(?:\s+et\s+al\.)?)\s*\((\d{4}[a-z]?)\)", ref or "")
    if m:
        return f"{m.group(1)}, {m.group(2)}"
    return (ref or "").split("[")[0].strip()[:56]


def load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def main():
    old = load("poles_rot30.json")
    recon = {p["code"]: (p.get("recon_lat"), p.get("recon_lon"), p.get("recon_age"))
             for p in old["poles"]}

    poles = []
    with SRC_CSV.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            code = r["Code"].strip()
            a95, dp, dm = num(r["A95"]), num(r["dp"]), num(r["dm"])
            rr = recon.get(code)
            poles.append({
                "code": code,
                "series": "manuscript",
                "unit": r["Unit"].strip(),
                "age": num(r["Age_Ma"]),
                "age_min": num(r["Age_min"]),
                "age_max": num(r["Age_max"]),
                "plat": num(r["PLAT"]),
                "plon": num(r["PLONG"]),
                "a95": a95, "dp": dp, "dm": dm,
                "err_mode": "dpdm" if (dp is not None and dm is not None)
                            else ("circle" if a95 is not None else "none"),
                "grade": r["Grade"].strip(),
                "reference": r["Source"].strip(),
                "author": author_year(r["Source"]),
                "doi": r["DOI"].strip(),
                "table": r["Source_table"].strip(),
                "notes": r["Notes"].strip(),
                "inc_corr": r["IncCorr"].strip(),
                "rot_applied": r["ROT30_applied"].strip().lower() == "yes",
                "rot_plat": num(r["ROT30_PLAT"]),
                "rot_plon": num(r["ROT30_PLONG"]),
                "recon_lat": rr[0] if rr else None,
                "recon_lon": rr[1] if rr else None,
                "recon_age": rr[2] if rr else None,
            })

    # B / C series: from local self-built Q-R table + Huang et al. (2018) Table 1.
    extra = load("extra_poles.json")
    for p in poles:
        p.setdefault("slat", None)
        p.setdefault("slon", None)
        p.setdefault("clat", None)
        p.setdefault("clon", None)
        p.setdefault("q", "")
        p.setdefault("r", "")
    poles = poles + extra["qr"] + extra["huang"]

    # ---------- polarity convention: pre-Cambrian -> southern hemisphere ----------
    # A VGP and its antipode are equivalent representations of the same directions.
    # For every pole older than the Cambrian base whose reported-polarity
    # palaeolatitude is NORTH, choose the antipodal polarity so that the
    # reference site sits in the SOUTH (lambda -> -lambda).
    CAMBRIAN_BASE = 538.8
    ref_site = (extra["meta"]["reference_point"]["lat"],
                extra["meta"]["reference_point"]["lon"])
    for p in poles:
        plat = p["rot_plat"] if (p["rot_applied"] and p["rot_plat"] is not None) else p["plat"]
        plon = p["rot_plon"] if (p["rot_applied"] and p["rot_plon"] is not None) else p["plon"]
        lam = paleolat_deg(plat, plon, ref_site)
        p["paleolat_as_reported"] = round(lam, 3)
        p["polarity_flip"] = bool(p["age"] >= CAMBRIAN_BASE and lam > 0)

    dup_rows = "".join(
        f"<li><code>{r['code']}</code>（{r['age']:.0f} Ma，{r['plat']}/{r['plon']}）"
        f" → 保留 <b>{r['keep']}</b>：{r['why']}</li>"
        for r in extra["meta"]["removed_duplicates"])

    default_codes = [p["code"] for p in poles if p["rot_applied"]]
    # Every pre-Triassic pole is a *selectable* candidate for the local 30°
    # rotation.  Default selection stays the 4 published, rotated poles.
    pre_tri = [p for p in poles if p["age"] >= TRIASSIC_BASE]
    pre_tri_codes = [p["code"] for p in pre_tri]
    n_tri = len(poles) - len(pre_tri)
    by_pre = {k: sum(1 for p in pre_tri if p["series"] == k)
              for k in ("manuscript", "qr", "huang")}
    # These counts are injected into the template and the sources panel so the
    # prose never drifts when the Wednesday sync adds/removes a pole.
    # Compact a sorted list of Q codes into "Q01、Q08–Q13" style prose so the
    # sources panel never shows stale codes after an upstream row insertion.
    def compact_codes(codes):
        ns = sorted(int(c[1:]) for c in codes if c.startswith("Q") and c[1:].isdigit())
        spans, start, prev = [], None, None
        for n in ns:
            if start is None:
                start = prev = n
            elif n == prev + 1:
                prev = n
            else:
                spans.append((start, prev))
                start = prev = n
        if start is not None:
            spans.append((start, prev))
        return "、".join(f"Q{a:02d}" if a == b else f"Q{a:02d}–Q{b:02d}"
                        for a, b in spans)

    by_series = {k: sum(1 for p in poles if p["series"] == k)
                 for k in ("manuscript", "qr", "huang")}
    qr_ages = [p["age"] for p in poles if p["series"] == "qr"]
    removed = extra["meta"]["removed_duplicates"]
    ndup2 = sum(1 for x in removed if x["code"] in ("H056", "H054"))
    COUNT_TOKENS = {
        "__NDEF__": str(len(default_codes)),
        "__NPRE__": str(len(pre_tri)),
        "__NPRE_A__": str(by_pre["manuscript"]),
        "__NPRE_B__": str(by_pre["qr"]),
        "__NPRE_C__": str(by_pre["huang"]),
        "__NTRI__": str(n_tri),
        "__NTOTAL__": str(len(poles)),
        "__NA__": str(by_series["manuscript"]),
        "__NB__": str(by_series["qr"]),
        "__NC__": str(by_series["huang"]),
        "__NPRECAM__": str(sum(1 for p in poles if p["age"] >= CAMBRIAN_BASE)),
        "__BSPAN__": (f"{max(qr_ages):.0f}–{min(qr_ages):.0f} Ma"
                      if qr_ages else "—"),
        "__BYOUNGEST__": f"{min(qr_ages):.0f}" if qr_ages else "—",
        "__QRKEPT__": compact_codes([p["code"] for p in poles
                                     if p["series"] == "qr"]),
        "__QRNEW__": compact_codes([p["code"] for p in poles
                                    if p["series"] == "qr" and p["age"] <= 260.5]),
        "__QPOST__": compact_codes([p["code"] for p in poles
                                    if p["series"] == "qr" and p["age"] < CAMBRIAN_BASE]),
        "__NDUP__": str(len(removed)),
        "__NDUP1__": str(len(removed) - ndup2),
        "__NDUP1_QR__": str(sum(1 for x in removed if x["series"] == "qr")),
        "__NDUP2__": str(ndup2),
    }

    def fill_counts(text):
        for token, value in COUNT_TOKENS.items():
            text = text.replace(token, value)
        return text

    sources_html = fill_counts(SOURCES_HTML.replace("__DUPLICATE_ROWS__", dup_rows))

    payload = {
        "poles": poles,
        "sites": SITES,
        "series_meta": {
            "manuscript": {"name": "本稿表 1", "color": "#1d4ed8", "shape": "circle"},
            "qr": {"name": "自建 Q-R 表·华南", "color": "#0f766e", "shape": "square"},
            "huang": {"name": "Huang 2018 表 1（O–T）", "color": "#7c3aed", "shape": "diamond"},
            # Panel ⑤: user-supplied poles.  Empty in the shipped dataset; the
            # page appends records at runtime (browser localStorage only).  The
            # template also defends with SM.custom = SM.custom || {...}.
            "custom": {"name": "我的数据", "color": "#e11d48", "shape": "star"},
        },
        "reference_point": extra["meta"]["reference_point"],
        "lat_domain": {"age_min": 200, "age_max": 832, "lat_min": -90, "lat_max": 90},
        "formula": extra["meta"]["formula"],
        "cambrian_base": CAMBRIAN_BASE,
        "triassic_base": TRIASSIC_BASE,
        "local_candidate_codes": pre_tri_codes,
        "polarity_default": True,
        "duplicates_removed": extra["meta"]["removed_duplicates"],
        "kept_but_similar": extra["meta"]["kept_but_similar"],
        "rotation_default": {
            "lat": 30.854, "lon": 111.564, "angle": 30.0,
            "codes": default_codes,
            "reference": "Yang, Xiao, Yang, Hu & Jing (in prep.), Fig. 1c / Table S6; "
                         "Zenodo doi:10.5281/zenodo.23415663",
        },
        "plate_default": {"lat": 0.0, "lon": 0.0, "angle": 0.0, "enabled": False},
        "coast_present": load("coastlines_present.json")["fc"],
        "sc_present": load("south_china_present.json")["fc"],
        "coast_recon": load("coastlines_recon.json")["ages"],
        "sc_recon": load("south_china_recon.json")["ages"],
        "sources_html": sources_html,
    }

    tpl = TEMPLATE.read_text(encoding="utf-8")
    js = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    # Guard against </script> inside data strings breaking the inline script.
    js = js.replace("</", "<\\/")
    html = fill_counts(tpl).replace("__DATA__", js)

    d3_path = ROOT / "vendor" / "d3.v7.min.js"
    if not d3_path.exists():
        raise FileNotFoundError(f"missing local d3: {d3_path}")
    html = html.replace('<script src="__D3__"></script>',
                        "<script>" + d3_path.read_text(encoding="utf-8") + "</script>")

    PAGES.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} ({len(html):,} bytes)")
    by = {}
    for p in poles:
        by[p["series"]] = by.get(p["series"], 0) + 1
    print(f"poles: {len(poles)} {by}, default rotated: {default_codes}")
    ages = [p["age"] for p in poles]
    print(f"age span: {min(ages):.1f}–{max(ages):.1f} Ma")
    flipped = [p["code"] for p in poles if p["polarity_flip"]]
    print(f"antipodal (pre-{CAMBRIAN_BASE} Ma, southern hemisphere): {len(flipped)}")
    print(f"  {flipped}")
    print(f"duplicates removed: {[r['code'] for r in extra['meta']['removed_duplicates']]}")


if __name__ == "__main__":
    main()
