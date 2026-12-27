# EEG Alpha Reactivity: Eyes Open vs Eyes Closed

基于 PhysioNet 公开脑电数据集（EEGBCI）的可复现分析：**闭眼时枕区 alpha 波（8–13 Hz）相对功率是否显著高于睁眼**。

> 定位：个人可复现分析项目（replication + clean pipeline），用于展示数据加载、预处理、特征提取、配对统计与可视化能力；不是论文，不宣称临床结论。

## 一句话结果

**30 名受试者中 30/30 在闭眼时的枕区相对 alpha 功率高于睁眼**：相对 alpha 从 0.122（SD 0.093）升至 0.537（SD 0.216），均值差 0.415（95% CI 0.340–0.490）；配对 t(29) = 11.35，p = 3.4×10⁻¹²，Cohen's dz = 2.07；Wilcoxon p = 1.9×10⁻⁹。这是经典的 alpha 阻断/同步现象——本项目的价值在可复现流程，不在结果新颖。

## 研究问题

1. 闭眼（eyes closed, EC）时的枕区 alpha 相对功率是否高于睁眼（eyes open, EO）？
2. 效应有多大（均值差、Cohen's dz）、个体间是否一致（多少被试 EC > EO）？

## 数据

- 来源：PhysioNet **EEG Motor Movement/Imagery Dataset**（`eegmmidb` 1.0.0）
- 109 名受试者，64 导 10-10 系统，采样率 160 Hz
- 使用 **run 1（睁眼静息 60 s）** 与 **run 2（闭眼静息 60 s）**
- 本仓库默认取 subject 1–30；数据自动下载并缓存到 `data/edf/`（**不进入 Git**）

## 快速开始（Windows）

虚拟环境与依赖已安装好（`.venv/`，MNE-Python 1.13.2）。在仓库根目录双击即可运行：

| 文件 | 作用 | 本机耗时 |
|---|---|---|
| `run_day1.bat` | Day 1 冒烟测试：读 1 个被试、算相对 alpha、出一张 PSD 图 | 几秒 |
| `run_all.bat` | 主流程：预处理 → 特征 → 统计 → 三张图（**每次全量重算**） | 约 6 秒 |
| `run_sensitivity.bat` | 敏感性分析：换 PO3/POz/PO4 导联，输出 `*_alt.*` | 约 6 秒 |

> 本机已缓存 subject 1–30 的 60 个 EDF（`data/edf/`，约 76 MB），直接跑 `run_all.bat` 约 6 秒完成。换机器时首次运行会自动并行下载（8 并发约 18–20 分钟），之后走缓存。
> **改过 `src/config.py` 的参数（如频带）后，直接重跑 `run_all.bat` 即可生效**——批处理不加 `--skip-existing`，每次都从 EDF 重算。

等价的命令行写法（在仓库根目录）：

```bat
.venv\Scripts\python.exe scripts\day1_smoke_test.py
.venv\Scripts\python.exe -m src.run_all --subjects 1-30 --workers 8
.venv\Scripts\python.exe -m src.run_all --subjects 1-30 --workers 8 --channels alt
```

（`--skip-existing` 可跳过已有 `results/per_subject/*.npz` 的被试，只重算统计与图；扩到 109 人时有用。）

输出位置：

- `results/alpha_by_subject.csv`：每个被试每条件的 alpha 特征
- `results/stats.txt` / `stats.json`：配对统计结果
- `results/figures/01_psd_eo_vs_ec.png`：平均 PSD（±SEM）
- `results/figures/02_paired_rel_alpha.png`：个体配对图
- `results/figures/03_topomap_ec_minus_eo.png`：组均 EC−EO 相对 alpha 地形图

## 仓库结构

```
eeg-alpha-reactivity/
├── src/
│   ├── config.py      # 参数：频带、通道、截取时间窗、被试范围
│   ├── data.py        # 并行下载 EDF（S3 直链）与读取、通道名规范化
│   ├── features.py    # 滤波/重参考/截取 + Welch PSD + 相对 alpha 特征
│   ├── stats.py       # 配对 t、Wilcoxon、Cohen's dz、95% CI
│   ├── plots.py       # 三张图
│   └── run_all.py     # 端到端入口（可断点续跑）
├── scripts/
│   ├── day1_smoke_test.py
│   └── download_data.py
├── results/           # CSV、统计结果、图（per_subject/ 本地缓存不入库）
├── requirements.txt
├── run_day1.bat / run_all.bat
└── LICENSE (MIT)
```

## 方法

1. 读取 EDF；`mne.datasets.eegbci.standardize` 统一通道名（如 `Fc5.` → `FC5`）
2. 1–40 Hz FIR 带通滤波；平均参考（average reference）；截取 5–55 s（丢弃首尾瞬态）
3. Welch PSD：`n_fft=1024`、`n_overlap=512`（频率分辨率 160/1024 ≈ 0.156 Hz）
4. 特征：
   - alpha 功率 = 8–13 Hz 内 PSD 求和（频带积分）
   - 总功率 = 1–40 Hz 内 PSD 求和
   - 相对 alpha = alpha / total（在 **O1、Oz、O2** 三个先验枕区导联取均值，降低个体电阻/幅度差异）
5. 统计：被试内配对 t 检验（EC vs EO），Wilcoxon 符号秩作稳健性对照，报告 Cohen's dz 与均值差 95% CI
6. 图：平均 PSD ± SEM、个体配对图、组均 EC−EO 相对 alpha 地形图（colin27_1005 电极坐标）

## 结果（N=30，subject 1–30）

| 指标 | 值 |
|---|---|
| EO 相对 alpha（mean ± SD） | 0.122 ± 0.093 |
| EC 相对 alpha（mean ± SD） | 0.537 ± 0.216 |
| 均值差（EC − EO），95% CI | 0.415 [0.340, 0.490] |
| 配对 t 检验 | t(29) = 11.35，p = 3.45×10⁻¹² |
| 效应量 | Cohen's dz = 2.07 |
| Wilcoxon 符号秩 | W = 0.0，p = 1.86×10⁻⁹ |
| 个体一致性 | 30/30 名被试 EC > EO；比值中位数 EC/EO = 5.26 |

结论：闭眼时枕区相对 alpha 功率显著、稳定地高于睁眼，效应量大且方向在 30/30 名个体上一致。完整数字见 `results/stats.txt` 与 `results/stats.json`。

**敏感性分析（换导联集合 PO3/POz/PO4，同一批 30 人）**：EO = 0.131 ± 0.106，EC = 0.523 ± 0.224，差 0.392，t(29) = 10.86，p = 9.9×10⁻¹²，dz = 1.98，30/30 EC > EO——结论不依赖枕区导联的选择。输出见 `results/alpha_by_subject_alt.csv`、`results/stats_alt.txt` 与 `results/figures/alt_*.png`。

![PSD](results/figures/01_psd_eo_vs_ec.png)
![paired](results/figures/02_paired_rel_alpha.png)
![topomap](results/figures/03_topomap_ec_minus_eo.png)

## 我的选择与局限

**我做的三个非教程默认选择**

1. **被试内自身对照**：同一受试者 EO vs EC，消除个体间差异
2. **相对功率而非绝对功率**：避免个体阻抗/整体幅度差异被读成 alpha 效应
3. **敏感性分析（D9）**：换一组后部导联 PO3/POz/PO4（`--channels alt` / `run_sensitivity.bat`）重跑同一批 30 人，确认结论不依赖枕区导联的选择（换绝对功率、剔除极端被试两项留作后续）

**局限（写进 README，也是面试加分点）**

1. run 1→2 顺序固定（EO 先、EC 后），存在时间/顺序混杂
2. 只做滤波 + 平均参考，未做 ICA 去眼电/肌电、未剔除坏段
3. 每人只有 60 s，测量信度有限
4. 仅 30 人、且非随机抽样（前 30 名）
5. 结论仅限「健康人静息态 alpha 反应」的方法学演示
6. 地形图用平均参考电位插值，边缘电极处存在插值伪影，只作定性展示，不做源定位推断

## 当前状态与学习清单

代码、数据、结果已全部就位（`results/` 下 CSV、统计、三张主图与敏感性分析结果）。下面这份清单的用途已从「待办」转为**学习路径**：每条都对应仓库里已有的产物，亲手跑通、能脱稿讲清每一步的取舍、能改一版并解释结果变化，才算真正属于你。

- [x] D1 环境 + 仓库 + 读入第 1 个 EDF（`scripts/day1_smoke_test.py`）
- [x] D4 30 个被试 → `results/alpha_by_subject.csv`
- [x] D5 两张主图（`01_psd_eo_vs_ec.png`、`02_paired_rel_alpha.png`）
- [x] D6 配对 t、Wilcoxon、dz（`results/stats.txt`、`stats.json`）
- [x] D8 地形图（`03_topomap_ec_minus_eo.png`）
- [x] D9 敏感性分析（`run_sensitivity.bat` → `*_alt.*`）
- [x] D10 拆代码与一键复现（`src/` 分模块 + `run_all.bat`）
- [x] D12 README 完整版
- [ ] 学习 ①：不看代码，能讲清「滤波 → 平均参考 → Welch PSD → 相对 alpha → 配对检验」每一步为什么这么做
- [ ] 学习 ②：把 `src/config.py` 的 `ALPHA_BAND` 从 8–13 改成 7–14 重跑，观察统计量怎么变，并能解释
- [ ] 学习 ③（可选，加分）：D11 用 alpha 特征训练逻辑回归区分睁/闭眼，留一被试交叉验证
- [ ] 待办：D13 3 分钟口述稿 + 录音

## 面试 3 句话模板

> 我用 PhysioNet 公开 EEG 数据做了一个可复现的小项目：30 个受试者睁眼/闭眼各 1 分钟静息脑电，MNE 做 1–40 Hz 滤波和平均参考，计算枕区相对 alpha 功率，配对检验显示闭眼显著升高（t = 11.35，p = 3.4×10⁻¹²，dz = 2.07），代码和图在 GitHub。另做了导联与指标的敏感性分析；局限是未做 ICA 与伪迹剔除。

## 数据引用

- Schalk G, McFarland DJ, Hinterberger T, Birbaumer N, Wolpaw JR. BCI2000: a general-purpose Brain-Computer Interface (BCI) system. *IEEE Trans Biomed Eng*. 2004;51(6):1034-1043.
- Goldberger A, et al. PhysioBank, PhysioToolkit, and PhysioNet: components of a new research resource for complex physiologic signals. *Circulation*. 2000;101(23):e215-e220.
- MNE-Python: Gramfort A, et al. MEG and EEG data analysis with MNE-Python. *Front Neurosci*. 2013;7:267.

## 日志

- 2026-12-19（D1，环境搭建）：创建仓库、`.venv` 与依赖（MNE 1.13.2 等）；冒烟测试通过；完整 pipeline 写好并跑通 N=30（subject 1–30，60 个 EDF 已缓存）；产出 `results/` 下 CSV、统计结果与三张图，README 已填入正式数字；首个 commit 完成。
- 2026-12-19（当日补齐）：`run_all.bat` 去掉 `--skip-existing`（改 `config.py` 参数后直接重跑即生效），新增 `run_sensitivity.bat`；README 状态与「选择/局限」与代码对齐。
- 2026-12-27：作者身份统一为 ZhangCY（`LICENSE` 与 Git 提交身份），准备公开到 GitHub。
- 下一棒：按「当前状态与学习清单」自己跑通、改一版、写口述稿。

## 作者与许可

ZhangCY（GitHub: [@Baasha-Zhang](https://github.com/Baasha-Zhang)，451924495@qq.com）· MIT License · 数据来自 PhysioNet EEGBCI（公开数据集，CC BY 4.0），本仓库不含原始数据。
