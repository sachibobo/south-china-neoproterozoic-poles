# 华南古地磁极与古纬度演化（832–200 Ma）

**在线交互页**：<https://sachibobo.github.io/south-china-neoproterozoic-poles/>

一个自包含的单文件交互网页（`index.html`，内联 d3 + 海岸线 + 数据，无网络依赖）：球面正交投影显示 **58 个古地磁极**、A95 置信圆 / dp–dm 置信椭圆、**可建多个独立旋转组的局部校正**（各组 Euler 极/角度/参与极集独立，结果按组色同时展示）、板块重建，以及 **832–200 Ma 参考点古纬度演化曲线**。全部几何在浏览器实时计算，支持 SVG / PNG / CSV / JSON 下载。

> 本仓库是桌面投稿稿件 `SC In Rodinia.docx` 的**独立可交互补充材料**，不替代稿件。系列 A 与稿件表 1 一致。

## 数据（三组，全部来自本机，不读图、不上网）

| 系列 | 极数 | 年龄范围 | 来源 |
|---|---|---|---|
| A · 本稿表 1 | 14 | 831.5–510 Ma | `data/south_china_poles_rot30.csv`；逐条核原始出处，含 A95 / dp–dm 与 DOI |
| B · 自建 Q-R 筛选表·华南 | 6 | 580–385 Ma | `/Users/sachi/WorkBuddy/2026-11-04-23-24-38/output/全球板块古地磁极数据表_1300-200Ma_Q-R筛选.xlsx` 中 South China / Yangtze 行（Q≥4 或 R≥4） |
| C · Huang et al. (2018) 表 1 华南段 | 38 | 505–240 Ma | 本机 Zotero 全文 PDF，*Earth-Science Reviews* 186: 8–36 |

合计 **58 极，831.5–240 Ma**。C 表用时代代码，横轴年龄按 ICS 2023 阶段界线取近似中值，**非直接定年**；A95 原文为 dp/dm 时取较大值；原文带 * 标记的极仍列出、未做二次剔除。**240–200 Ma 无达标极，图上留灰带、不插值、不补造数据**。

## 关键约定

- **极性（南半球）**：寒武纪底界 **538.8 Ma** 之前的 14 个极统一取**对跖极**（plat → −plat，plon → plon+180°），参考点古纬度全部为**南纬 −21.5°～−80.1°**；寒武纪及以后保持原报告极性。页面 ① 面板的「寒武纪前统一南半球」开关可关闭，回到原报告极性对照。
- **去重（两轮共 9 条）**：与 SC 编号重复的 7 条（Q01–Q06、H060）保留 SC 编号；B/C 完全重叠的 2 条（H056→Q09、H054→Q10）保留自建 Q-R 表侧。**Q07 保留**：Zhang et al. (2015) 陡山沱三段 580 Ma / 25.9°N,185.5°E 与 DSTM3（Jing et al. 2018，595 Ma，31.3°N/169.8°E）角距 14.8°、古纬度差 15.4°，属不同研究的不同极。同期 3–15° 的近邻与 Huang 表内部不同 GPMDB 编号的独立行均不判重复。
- **多组局部旋转（核心交互）**：② 面板可建**任意多个独立旋转组**，每组有自己的名称、颜色、Euler 极、角度与参与极集合。**不同的极可以经历不同的旋转，各组结果按组色同时画在球面上**——球面左上角列出各组参数并标出各组 Euler 轴（⊕ 十字圈），极点、误差圈、古纬度曲线点描边均按组着色；前后对比连线在多组时按各段组色分步绘制。一个极若被多组勾选，按 **R1 → R2 → …** 顺序**依次叠加**（罗德里格复合），球面用虚线外环标出。组名、Euler 纬度/经度/角度、启用开关、参与极均可改，可添加/删除组；「恢复默认（仅 R1）」回到论文单组版。
- **默认组 R1**：Euler 极 **30.854°N / 111.564°E，+30°**（罗德里格球面刚体旋转），默认仅 SC02 / SC08 / SC09 / **DSTM3** 参与；**南沱组 NT（SC10）不旋转**（采样在黄陵背斜旋转域之外）。新增组默认角度 0、极集为空，**不会改变任何坐标**。单组默认参数下 4 个基准极与 `data/south_china_poles_rot30.csv` 的 ROT30_PLAT/PLONG 吻合到 0.001° 以内。
- **候选极（每组都能勾三叠纪之前全部极）**：三叠纪底界 **251.9 Ma**（ICS 2023 印度阶底界）之前的地层都可能经历过三峡／黄陵背斜一带的局部垂轴旋转，故**每个旋转组**都列出**全部 42 个三叠纪前极**（A 14 + B 6 + C 22，按系列分组，附「全选 42 极 / 全部取消 / 默认 4 极」），勾选即按**该组**的 Euler 参数实时重算球面位置、误差圈、古纬度与曲线。明确属三叠纪的 16 个极（T1 249 Ma、T2 240 Ma）不列入。把 B / C 极勾上属于**敏感性检验**，并不代表认为它们确实发生过该旋转（B / C 来自全华南不同剖面，正式 APWP 仍需按剖面构造位置逐一判断）。CSV / JSON 导出含每组完整 Euler 参数与极集、每个极的组链与各段位移，可完全复现。
  > 下列计数为**当前版本快照**（58 极数据集）。网页内的 42 / A14+B6+C22 / 16 / 默认 4 极等数字均由 `scripts/render_interactive.py` 的 `COUNT_TOKENS` 在重渲染时按数据自动填入，上游补进新极后无需改模板；本 README 的计数需随版本手工同步。候选集本身在浏览器按 `age ≥ triassic_base` 实时计算，组数与各组参数则是运行时状态。
- **古纬度**：sin λ = sin(plat)·sin(slat) + cos(plat)·cos(slat)·cos(plon−slon)，参考点默认 **29.58°N / 106.56°E**（自建表 / poles.xlsx Table S4 克拉通中心），可在曲线面板改；误差棒取 A95（或 dm）。
- **变换顺序**：发表 / Li 2023 重建基准坐标 → ② 各组局部旋转（R1→R2…，仅各组勾选极）→ 用户自定义板块旋转（全部极）。对跖变换与罗德里格旋转可交换（R(−v) = −R(v)），故极性链贯穿误差圈、椭圆、前后对比连线与曲线；单组默认参数与 CSV 的 ROT30 坐标吻合到 0.001° 以内。多组叠加时「校正前」位置仍用同一链条但跳过所有局部旋转，分步连线每段为该次旋转前后的球面大圆。

## 文件结构

| 路径 | 内容 |
|---|---|
| `index.html` | **站点入口**，`pages/south_china_poles_globe_interactive.html` 的发布副本（由周同步任务更新） |
| `pages/south_china_poles_globe_interactive.html` | 主交付：58 极、多组局部旋转、古纬度曲线、可编辑重建与下载 |
| `pages/south_china_poles_globe.html`、`pages/south_china_poles_globe_rot30.html` | 早期两版（13 极，1000–539 Ma 筛选 + pyGPlates 椭圆），保留作历史版本 |
| `data/south_china_poles_rot30.csv` | 系列 A，14 极，含 ROT30_PLAT/PLONG 与 ROT30_applied |
| `data/south_china_poles_1000_539*.csv` | 早期筛选表与完整汇编备份 |
| `assets/extra_poles.json` | 系列 B / C 的极数据 + 去重审计 + 参考点 / 算法元数据 |
| `assets/*coast*.json`、`assets/south_china_*.json` | 海岸线与华南板块轮廓（现今 + 年龄快照） |
| `scripts/build_extra_poles.py` | 从自建 XLSX 与 Zotero PDF 抽取 B / C 系列并去重 |
| `scripts/render_interactive.py`、`scripts/template_interactive.html` | 单文件网页生成器与模板 |
| `scripts/build_assets.py` 等 | 早期版本的 pyGPlates 资产构建脚本 |
| `vendor/d3.v7.min.js` | 内联用 d3 v7（页面无外部依赖） |

## 复现

```bash
# 需要 lxml + pymupdf（本机 /usr/local/bin/python3 已具备）
/usr/local/bin/python3 scripts/build_extra_poles.py
python3 scripts/render_interactive.py
cp pages/south_china_poles_globe_interactive.html index.html
```

早期两版另需 pyGPlates：`~/pygplates_venv/bin/python scripts/build_assets.py` / `build_rot30.py`，再跑对应的 `render*.py`。

## 来源与合规

- 极数据全部来自已发表同行评议文献（含 DOI）与自建筛选表；B/C 的年龄为时代代码近似中值，正式 APWP 请回原文核 Q 值并自行筛选。
- 球面海岸线为 **Natural Earth 50 m 公共领域数据**，华南板块轮廓来自 Li, Liu & Ernst (2023) *Earth-Science Reviews* 238:104336 全板块模型（doi:10.1016/j.earscirev.2023.104336），**仅作古地理背景参考，不含现代行政界线或国界**，也不调用任何在线地图服务 / API。**正式出版或对外展示时，请按期刊与自然资源部要求补充审图号与标准地理底图**——此项为已知待办。
- 数据为文献汇编，引用请回到原始文献；代码可自由复用。
