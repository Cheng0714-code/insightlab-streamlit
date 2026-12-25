# InsightLab · 数据分析工作台

一个用 [Streamlit](https://streamlit.io/) 构建的中文 Web 数据分析应用：上传自己的 CSV / XLSX，或直接使用内置零售示例，在同一处完成**清洗、筛选、探索、相关性分析、质量检查与明细导出**。

> **在线体验（已部署）**：[https://insightlabcheng0714.streamlit.app](https://insightlabcheng0714.streamlit.app) ｜ **源码**：[cheng0714-code/insightlab-streamlit](https://github.com/cheng0714-code/insightlab-streamlit)

![InsightLab 经营总览](assets/overview.png)

> 内置的 `data/retail_sales.csv` 是为演示而生成的合成数据，不代表真实业务。

## 能做什么

| 页面 | 可以完成的分析 |
| --- | --- |
| **经营总览** | 自动识别销售额、利润、订单等业务字段；查看核心 KPI、时间趋势、品类 / 地区排行与自动生成的文字洞察。选定日期范围时，部分 KPI 会与等长的上一周期比较。 |
| **探索分析** | 自由选择指标、聚合方式（求和、平均、中位数、最大值、非空计数）、分组维度；时间维度可按日 / 周 / 月 / 季聚合。联动查看排行柱状图或趋势图、分布直方图与聚合明细。 |
| **相关性洞察** | 选择最多 8 个数值字段生成 Pearson 相关矩阵热力图、最强关联排行；选择 X / Y / 着色字段查看带线性趋势线的散点图。 |
| **数据质量** | 查看重复行、缺失值、完整率、字段类型构成；浏览字段档案，以及每个字段的七数概括、日期范围或高频取值。 |
| **明细数据** | 在当前筛选结果中跨字段搜索；导出搜索后的全部记录为 UTF-8 BOM CSV，可直接用 Excel 打开。 |

### 不只是“能读内置示例”

- **容错读取**：CSV 自动尝试常见编码与分隔符；XLSX 读取第一个非空工作表。空文件、损坏文件、超限文件会得到中文提示，并安全回退到内置示例。
- **字段自动识别**：区分数值、日期、布尔、文本与高基数标识字段（如订单编号），业务指标不靠写死的列名。
- **透明的清洗日志**：移除完全重复行；数值缺失按列中位数填补；文本缺失填为「未知」；日期缺失保留。每项规则可独立关闭，且不改写原始文件。
- **任意表格都有降级路径**：没有日期列时隐藏日期筛选；没有数值列时仍可看数据质量、明细与记录数；无法计算相关性时给出明确空态，而不是报错。
- **筛选贯穿分析**：侧栏的日期与分类条件同时作用于总览、探索、相关性、质量与明细页面，随时可一键清除。
- **可解释的图表**：图表悬停展示精确值；自动选择时间粒度和 Top N；自动解读会区分求和、平均值、计数等口径，不把排行值说成“贡献占比”。
- **响应式视觉设计**：自定义主题与样式，提供图标、卡片化层级、空态、加载回退与窄屏布局。

## 快速开始

需要 **Python 3.11 或更高版本**。本项目在 Windows + Python 3.14.6 上验证，部署时建议选择 Python 3.12。运行依赖已锁定在 `requirements.txt` 中。

### Windows（PowerShell）

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

如果 PowerShell 阻止激活脚本，可以不激活，直接使用虚拟环境里的解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

浏览器通常会自动打开 `http://localhost:8501`。若没有自动打开，手动访问该地址即可。停止服务时在终端按 `Ctrl+C`。

## 三分钟上手

1. **选择数据**：默认加载 878 行、15 列的零售示例。点侧栏的 **Upload** 上传自己的 `.csv` 或 `.xlsx`，读取成功后数据源卡会变为「我的数据」。上传失败时页面会说明原因并回退到示例；也可点「恢复内置示例」。
2. **调整清洗规则**：展开「清洗规则」。三项规则默认开启，但只对当前会话生效；是否需要填补缺失值、是否移除重复行由你决定。数据质量页会说明实际处理了哪些内容。
3. **缩小分析范围**：用日期范围和分类下拉框筛选。每个分类框留空代表「全部」；选中后图表和指标会立即更新。下方的「清除全部筛选」可还原。
4. **切换工作台**：侧栏上方提供五个页面。经营总览看全局；探索分析回答具体问题；相关性洞察寻找变量间的线性关系；数据质量确认数据可信度；明细数据定位到单条记录并导出。

### 用自己的数据

- **CSV**：支持逗号、分号、制表符、竖线分隔，自动尝试 UTF-8 / UTF-16 / GB18030 / Big5 等常见编码。遇到无法识别的乱码，建议先在 Excel 中另存为「CSV UTF-8（逗号分隔）」。
- **XLSX**：读取第一个非空工作表；其他工作表不会合并。旧版 `.xls` 请先另存为 `.xlsx`（应用也会给出提示）。
- **限制**：单文件最大 25 MB，最多 100,000 行。达到限制时请拆分文件或先抽样。
- **列命名**：首行为表头。含日期含义的列名（如「订单日期」「创建时间」）有助于自动识别日期；例如「销售额」「利润」「数量」「单价」「折扣率」等业务含义列名可增强总览的自动解读，但非必需。
- **没有日期 / 数值列也能用**：应用会按实际字段降级展示。

> **隐私提醒**：应用代码不会把上传内容写到服务器项目目录；上传数据和分析结果只保留在当前 Streamlit 会话内。公开仓库里的应用是公开可访问的，请不要把敏感业务数据作为示例数据提交到 GitHub，也不要在公开演示中上传机密文件。

## 口径与设计说明

- **总览 KPI**：当检测到「销售额」与「利润」时显示销售额合计、利润合计、利润率（利润合计 ÷ 销售额合计）与订单数（有订单编号时按唯一值计数）。只识别到一个普通数值字段时，自动降级为合计、均值、最大值与记录数。
- **周期比较**：只有用户主动缩小了日期范围，且紧邻的等长上一周期内存在数据时，才显示环比变化；百分比类 KPI 的变化以百分点表示。
- **时间自动粒度**：日期跨度大于 730 天用季度，大于 120 天用月，大于 35 天用周，否则用日；探索分析中可手动覆盖。
- **相关性**：使用成对完整观测的 Pearson 线性相关系数。热力图颜色越深表示 |r| 越大。**相关不等于因果**；在样本量小、离群点或非线性关系下需谨慎解释。
- **明细导出**：下载的是当前清洗、筛选与关键词搜索之后的全部匹配行，不受页面表格可视区域影响。

## 项目结构

```text
insightlab-streamlit/
├── app.py                          # Streamlit 入口：侧栏、五个页面与交互
├── insightlab/
│   ├── data.py                     # CSV/XLSX 读取、类型推断、清洗、质量画像
│   ├── analysis.py                 # 角色识别、指标、分组聚合、相关与抽样
│   ├── charts.py                   # Plotly 图表构建与空态
│   ├── theme.py                    # 设计系统、CSS 与格式化
│   ├── sample_data.py              # 确定性合成零售数据生成器
│   └── __init__.py
├── data/retail_sales.csv           # 内置演示数据（UTF-8 BOM，878 行）
├── scripts/generate_sample_data.py # 重新生成示例数据
├── tests/                          # 数据、分析、图表与 AppTest 界面测试
├── .streamlit/config.toml          # 主题、上传大小、使用统计设置
├── .github/workflows/tests.yml     # GitHub Actions 自动运行 pytest
├── requirements.txt                # 运行时依赖（已验证版本）
├── requirements-dev.txt            # 运行时依赖 + pytest
├── DEPLOYMENT.md                   # GitHub → Streamlit Community Cloud 教程
└── assets/                         # README 展示截图
```

## 测试与质量保障

安装开发依赖并运行：

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

测试覆盖：

- **数据层**：示例数据契约、多种中文编码与分隔符、XLSX 首个非空表、错误文件提示、列名规范化、数值/日期/布尔推断、清洗日志与可关闭规则、字段画像。
- **分析层**：业务字段角色识别、动态 KPI、日期与分类组合筛选（包含结束日当天）、上期窗口、自动时间粒度、分组聚合、相关系数、关联排行、散点抽样。
- **图表层**：排行顺序、行列转置、空态、折线、直方图、散点分组与退化数据。
- **界面层**：用 Streamlit `AppTest` 启动真实入口，检查五个页面渲染、探索分析切换时间维度、相关性列不足的降级、筛选贯穿明细、搜索/清除、CSV 下载控件与 `?page=` 深链路由。

在本次交付环境中测试结果为 **44 passed, 1 skipped**：跳过项是当时使用的 Big5 无法编码简体测试夹具，并非应用测试失败。GitHub Actions 会在推送与 Pull Request 时用 Python 3.12 再跑一遍。

> Windows 上的已知环境提示：Streamlit 1.58 的 `AppTest` 在 Python 3.14 解释器退场时可能向 stderr 打印临时目录清理 `PermissionError`。它发生在 pytest 汇总之后，不影响测试退出码（0）或应用本身；若在自动化脚本里遇到，可用 `python -W ignore -m pytest` 运行。

## 重新生成示例数据

示例数据由固定随机种子生成，可重现：

```bash
python scripts/generate_sample_data.py
```

可选参数：`--output 自定义路径.csv`、`--seed 123`、`--days 365`。生成 2026 年 1 月 1 日开始的零售订单，售额与利润均为确定性计算结果。默认参数会把原示例覆盖为同一份数据（种子 `20260618`）。

## 部署到 Streamlit Community Cloud

完整的逐步教程、Git 命令、首次部署设置、更新流程与故障排查见 **[DEPLOYMENT.md](DEPLOYMENT.md)**。

最短路径：把整个项目推送到 GitHub 的公开仓库 → 登录 [share.streamlit.io](https://share.streamlit.io) → **Create app** → 选择仓库、分支 `main`、入口文件 `app.py` → 在 Advanced settings 选择 Python 3.12 → **Deploy**。应用不需要任何 API Key 或 Secrets 即可运行。

本仓库已按这条路径实际部署并上线到 [insightlabcheng0714.streamlit.app](https://insightlabcheng0714.streamlit.app)。如果你把项目复制到自己的账号，请把仓库、分支和子域名换成你自己的；详细对照见 [本次实际部署记录](DEPLOYMENT.md#9-本次实际部署记录)。
