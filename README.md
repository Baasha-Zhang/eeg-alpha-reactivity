# EEG Alpha Reactivity: Eyes Open vs Eyes Closed

基于 PhysioNet 公开脑电数据集（EEGBCI）的可复现分析：**闭眼时枕区 alpha 波（8–13 Hz）相对功率是否显著高于睁眼**。

> 定位：个人可复现分析项目（replication + clean pipeline），用于展示数据加载、预处理、特征提取、配对统计与可视化能力；不是论文，不宣称临床结论。

## 一句话结果

（N=30 正式结果待运行后填入；冒烟测试 N=2 已跑通，见「结果」）

## 研究问题

1. 闭眼（eyes closed, EC）时的枕区 alpha 相对功率是否高于睁眼（eyes open, EO）？
2. 效应有多大（均值差、Cohen's dz）、个体间是否一致（多少被试 EC > EO）？

## 数据

- 来源：PhysioNet **EEG Motor Movement/Imagery Dataset**（`eegmmidb` 1.0.0）
- 109 名受试者，64 导 10-10 系统，采样率 160 Hz
- 使用 **run 1（睁眼静息 60 s）** 与 **run 2（闭眼静息 60 s）**
- 本仓库默认取 subject 1–30；数据自动下载并缓存到 `data/edf/`（**不进入 Git**）

## 快速开始（Windows）

虚拟环境与依赖已安装好（`.venv/`，MNE-Python 1.13.2）。在仓库根目录：

```bat
:: Day 1 冒烟测试（读 1 个被试、算相对 alpha、出一张 PSD 图）
run_day1.bat

:: 完整流程（下载 → 预处理 → 特征 → 统计 → 三张图）
run_all.bat
```

等价的命令行写法：

```bat
.venv\Scripts\python.exe scripts\day1_smoke_test.py
.venv\Scripts\python.exe -m src.run_all --subjects 1-30 --workers 8 --skip-existing
```

输出位置：

- `results/alpha_by_subject.csv`：每个被试每条件的 alpha 特征
- `results/stats.txt` / `stats.json`：配对统计结果
- `results/figures/01_psd_eo_vs_ec.png`：平均 PSD（±SEM）
- `results/figures/02_paired_rel_alpha.png`：个体配对图
- `results/figures/03_topomap_log2_ratio.png`：log2(EC/EO) 相对 alpha 地形图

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
6. 图：平均 PSD ± SEM、个体配对图、组均 log2(EC/EO) 地形图（standard 1005 电极坐标）

## 结果

**冒烟测试（N=2，S001/S002，仅验证代码，不作结论）**

- 相对 alpha：EO = 0.173 ± 0.048，EC = 0.739 ± 0.030
- 2/2 被试 EC > EO；配对 t = 46.53，p = 0.014（N=2 时的 p 值无意义）
- 图见 `results/figures/` 下三张 PNG

**正式结果（N=30）**：运行 `run_all.bat` 后，把 `results/stats.txt` 中的数字与下面这段替换：

- EO: mean = __，SD = __
- EC: mean = __，SD = __
- 均值差（EC−EO）= __，95% CI [__, __]
- 配对 t = __，p = __，Cohen's dz = __
- Wilcoxon p = __；EC > EO 的被试数 = __ / 30
- 结论一句话：写在这里

![PSD](results/figures/01_psd_eo_vs_ec.png)
![paired](results/figures/02_paired_rel_alpha.png)
![topomap](results/figures/03_topomap_log2_ratio.png)

## 我的选择与局限

**我做的三个非教程默认选择**

1. **被试内自身对照**：同一受试者 EO vs EC，消除个体间差异
2. **相对功率而非绝对功率**：避免个体阻抗/整体幅度差异被读成 alpha 效应
3. **敏感性分析（D9）**：换 PO 导联（`--channels alt`）、换绝对功率、剔除极端被试，确认结论不依赖单点选择

**局限（写进 README，也是面试加分点）**

1. run 1→2 顺序固定（EO 先、EC 后），存在时间/顺序混杂
2. 只做滤波 + 平均参考，未做 ICA 去眼电/肌电、未剔除坏段
3. 每人只有 60 s，测量信度有限
4. 仅 30 人、且非随机抽样（前 30 名）
5. 结论仅限「健康人静息态 alpha 反应」的方法学演示

## 14 天计划（D1 已完成）

- [x] D1 环境 + 仓库 + 读入第 1 个 EDF（已搭好并跑通 `day1_smoke_test.py`）
- [ ] D2 读同一被试 run1/run2；滤波、平均参考；画 PSD
- [ ] D3 批量读 5 个被试；检查通道名与异常导联，写 QC 表
- [ ] D4 跑 30 个被试，生成 `alpha_by_subject.csv`
- [ ] D5 两张主图（PSD、配对图）
- [ ] D6 配对 t、Wilcoxon、dz，填进「结果」
- [ ] D7 缓冲/复盘；写 README 提纲
- [ ] D8 地形图
- [ ] D9 敏感性分析（导联集合 / 绝对 vs 相对 / 剔极端被试）
- [ ] D10 拆代码与一键复现（已提供骨架，自己重跑一遍）
- [ ] D11 可选：alpha 特征 + 逻辑回归区分睁闭眼，留一被试交叉验证
- [ ] D12 写完整 README
- [ ] D13 3 分钟口述稿 + 录音；准备 5 个答辩问题
- [ ] D14 公开 GitHub、加 LICENSE、写进简历与冷邮件

> 说明：代码骨架已写好，D2–D14 的价值在于你亲手跑一遍、能脱稿讲清楚每一步的取舍。

## 面试 3 句话模板

> 我用 PhysioNet 公开 EEG 数据做了一个可复现的小项目：30 个受试者睁眼/闭眼各 1 分钟静息脑电，MNE 做 1–40 Hz 滤波和平均参考，计算枕区相对 alpha 功率，配对检验显示闭眼显著升高（p = __，dz = __），代码和图在 GitHub。另做了导联与指标的敏感性分析；局限是未做 ICA 与伪迹剔除。

## 数据引用

- Schalk G, McFarland DJ, Hinterberger T, Birbaumer N, Wolpaw JR. BCI2000: a general-purpose Brain-Computer Interface (BCI) system. *IEEE Trans Biomed Eng*. 2004;51(6):1034-1043.
- Goldberger A, et al. PhysioBank, PhysioToolkit, and PhysioNet: components of a new research resource for complex physiologic signals. *Circulation*. 2000;101(23):e215-e220.
- MNE-Python: Gramfort A, et al. MEG and EEG data analysis with MNE-Python. *Front Neurosci*. 2013;7:267.

## 日志

- 2026-12-19：创建仓库、虚拟环境与依赖；S001/S002 冒烟测试通过；写好完整 pipeline 骨架（`src/`）与文档。
