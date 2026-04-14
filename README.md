# KADS-Kiwi 猕猴桃产业知识锚定型决策系统

<p align="center">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python Version">
  <img src="https://img.shields.io/badge/Streamlit-1.50+-red.svg" alt="Streamlit Version">
</p>

## 🥝项目简介

**KADS-Kiwi** (Knowledge-Anchored Decision System for Kiwi Industry) 是一个集成了专家知识、卫星遥感数据和贝叶斯因果推理的猕猴桃产业金融评估系统。该系统通过"知识与数据双驱动"的方式，为绿色信贷提供科学、透明的信用评估。

### 核心特性

- 🔬 **专家知识驱动**：将西农专家访谈转化为可计算的因果逻辑规则
- 🛰️ **卫星遥感验证**：利用 Landsat 8/9 影像进行 NDVI 跨年度分析
- 🧠 **贝叶斯推理**：基于因果网络的信用评分系统
- 📊 **数据合成**：CTGAN 生成高保真模拟数据，解决农业数据稀疏问题
- 💻 **Web 可视化**：Streamlit 交互式评估界面

## 🏗️ 系统架构

```
KADS-Kiwi/
├── config/               # 专家规则配置
│   └── expert_rules.yaml
├── core/                # 核心引擎
│   ├── gis_processor.py      # 卫星遥感处理
│   ├── synthesizer.py       # CTGAN数据合成
│   └── reasoning_brain.py  # 贝叶斯推理
├── data/                 # 数据目录
│   ├── raw_satellite/    # 原始卫星影像
│   └── synthetic_data/    # 合成数据
├── sensors/              # 卫星指数缓存
├── ui/                  # Streamlit界面
│   └── app.py
└── main.py              # 全流程入口
```

## 🚀 快速开始

### 环境要求

- Python 3.9+
- conda 或 virtualenv

### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/Liberlin-bit/Knowledge-Anchored-Decision-System-for-Kiwi-Industry.git
cd Knowledge-Anchored-Decision-System-for-Kiwi-Industry

# 2. 创建并激活环境
conda create -n kads-kiwi python=3.9 -y
conda activate kads-kiwi

# 3. 安装依赖
pip install -r requirements.txt
```

### 使用方法

#### 方式一：命令行运行

```bash
# 运行全流程
python main.py --all

# 仅提取卫星数据
python main.py --step extract

# 仅生成合成数据
python main.py --step synthesize

# 仅运行推理
python main.py --step reason
```

#### 方式二：Web 界面

```bash
# 启动 Streamlit 可视化界面
python main.py --ui

# 或直接运行
streamlit run ui/app.py
```

然后在浏览器打开 http://localhost:8501

## 📖 使用文档

### 1. 专家规则配置 (config/expert_rules.yaml)

系统通过 YAML 文件定义专家知识规则：

```yaml
fertilizer_tiers:
  Organic:
    score_multiplier: 3.0
  Green:
    score_multiplier: 1.5

credit_thresholds:
  A:
    min_score: 0.85
  B:
    min_score: 0.6
```

### 2. 卫星数据处理

系统支持 Landsat 8/9 Collection 2 Level-2 数据：

- 自动辐射定标：`DN × 0.0000275 - 0.2`
- 云掩膜过滤（基于 QA_PIXEL 位运算）
- 物候校正系数：1.08（8月→7月）

### 3. 贝叶斯推理

核心 DAG 拓扑：

```
Fertilizer → Trust_Node ← Satellite_Trend
Area_Size → Equipment → Trust_Node
Trust_Node + Gov_Order → Final_Credit_Score
```

## 📊 运行示例

### 卫星监测结果

| 地块 | 2023年8月NDVI | 2024年7月NDVI | 年度趋势 |
|------|-------------|-------------|--------|
| PARCEL_001 | 0.734 (校正后0.792) | 0.748 | -0.044 ↓ |

### 信用评估示例

```
输入:
- 肥料类型: Organic (有机肥)
- 设备等级: Advanced
- 政府订单: 有
- 卫星NDVI趋势: +0.05

输出:
- 信用评分: 0.95
- 信用等级: A
- 推理理由:
  - 卫星指标与申报管理方式高度吻合
  - 有政府/龙头企业订单，稳定性高
  - 规模化经营，设备先进
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed contribution guidelines.

## 📄 许可证

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 致谢

- 西北农林科技大学专家团队（猕猴桃种植知识）
- USGS NASA（Landsat 卫星数据）
- CTGAN/SDV 社区（数据合成技术）

---

<p align="center">Made with 🥝 for Kiwi Industry</p>
