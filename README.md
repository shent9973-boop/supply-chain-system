# supply-chain-system
基础供应链全流程管理平台
# 供应链全流程管理平台 (Supply Chain Management System)

一个基于 Python + Streamlit 构建的轻量级供应链数字化管理系统，覆盖供应商、物料、库存、采购、订单全流程。

## ✨ 功能特色

*   **🏷️ 供应商管理**：增删改查，并内置**多维度自动评分模型**（交付绩效、价格竞争力、价格稳定性、订单履约率）。
*   **📦 物料与库存**：物料档案管理，实时出入库操作，并支持**安全库存预警**。
*   **💰 智能采购比价**：自动分析报价，筛选最优供应商，并支持**一键生成采购订单**。
*   **📋 订单管理**：订单全生命周期状态跟踪（待审核 → 已批准 → 已发货 → 已完成）。
*   **🚨 预警中心**：集中监控库存不足、供应商评级过低、价格异常波动等风险。
*   **📥 数据导入导出**：支持 Excel / CSV 批量导入（含多 Sheet），并可一键导出全量数据。

## 🛠️ 技术栈

*   **前端/框架**: [Streamlit](https://streamlit.io/)
*   **核心语言**: Python 3.8+
*   **数据处理**: Pandas
*   **数据可视化**: Plotly
*   **数据持久化**: 本地 CSV 文件

## 🚀 快速开始

### 1. 环境准备
确保你的电脑已安装 Python 3.8 或更高版本。

### 2. 克隆项目
```bash
git clone https://github.com/[shent9973]/supply-chain-system.git
cd supply-chain-system
### 3. 安装依赖
bash
pip install -r requirements.txt
### 4. 启动应用
bash
streamlit run app.py
浏览器将自动打开 http://localhost:8501，即可开始使用。

### 🗂️ 项目结构
text
├── app.py                # 主程序
├── data/                 # 数据存储目录 (CSV文件)
├── requirements.txt      # Python 依赖包列表
├── 模板.xlsx             # Excel 数据导入模板
└── README.md             # 项目说明文档
### 👤 关于作者
一个热爱供应链管理与数据分析的开发者。欢迎交流！

如果这个项目对你有帮助，欢迎点个 ⭐Star 支持一下！
