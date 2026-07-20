import streamlit as st
import pandas as pd
import io
from datetime import datetime
import os
import plotly.express as px
import plotly.graph_objects as go

# ================== 页面配置 ==================
st.set_page_config(page_title="供应链全流程管理平台", layout="wide")

# ================== 数据持久化（CSV文件存储） ==================
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

FILES = {
    "suppliers": "suppliers.csv",
    "materials": "materials.csv",
    "quotations": "quotations.csv",
    "inventory": "inventory.csv",
    "orders": "orders.csv"
}


def load_data(filename):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame()


def save_data(df, filename):
    path = os.path.join(DATA_DIR, filename)
    df.to_csv(path, index=False)


# 初始化示例数据
if not os.path.exists(os.path.join(DATA_DIR, FILES["suppliers"])):
    suppliers = pd.DataFrame({
        "supplier_id": [1, 2, 3],
        "name": ["A五金厂", "B五金厂", "C塑胶厂"],
        "contact": ["张经理", "李经理", "王经理"],
        "phone": ["13800001111", "13800002222", "13800003333"],
        "rating": [4.5, 3.8, 4.0]
    })
    save_data(suppliers, FILES["suppliers"])

    materials = pd.DataFrame({
        "material_id": [101, 102, 103],
        "name": ["螺丝", "螺母", "塑料外壳"],
        "category": ["五金", "五金", "塑胶"],
        "unit": ["个", "个", "个"],
        "safety_stock": [100, 80, 50]
    })
    save_data(materials, FILES["materials"])

    inventory = pd.DataFrame({
        "material_id": [101, 102, 103],
        "quantity": [200, 60, 120],
        "last_updated": [datetime.today().strftime("%Y-%m-%d")] * 3
    })
    save_data(inventory, FILES["inventory"])

    quotations = pd.DataFrame({
        "quote_id": [1, 2, 3, 4],
        "material_id": [101, 101, 102, 103],
        "supplier_id": [1, 2, 1, 3],
        "price": [100, 90, 40, 25],
        "delivery_score": [4, 2, 3, 5],
        "stability_score": [5, 3, 2, 4],
        "quote_date": [datetime.today().strftime("%Y-%m-%d")] * 4
    })
    save_data(quotations, FILES["quotations"])

    orders = pd.DataFrame(
        columns=["order_id", "material_id", "supplier_id", "quantity", "unit_price", "total_price", "order_date",
                 "status"])
    save_data(orders, FILES["orders"])

# 加载数据
suppliers = load_data(FILES["suppliers"])
materials = load_data(FILES["materials"])
quotations = load_data(FILES["quotations"])
inventory = load_data(FILES["inventory"])
orders = load_data(FILES["orders"])


# ================== 辅助函数 ==================
def get_material_name(mid):
    row = materials[materials["material_id"] == mid]
    return row["name"].values[0] if not row.empty else "未知物料"


def get_supplier_name(sid):
    row = suppliers[suppliers["supplier_id"] == sid]
    return row["name"].values[0] if not row.empty else "未知供应商"


def get_inventory(mid):
    row = inventory[inventory["material_id"] == mid]
    return row["quantity"].values[0] if not row.empty else 0


def update_inventory(mid, new_qty):
    global inventory
    if mid in inventory["material_id"].values:
        inventory.loc[inventory["material_id"] == mid, "quantity"] = new_qty
    else:
        new_row = pd.DataFrame(
            {"material_id": [mid], "quantity": [new_qty], "last_updated": [datetime.today().strftime("%Y-%m-%d")]})
        inventory = pd.concat([inventory, new_row], ignore_index=True)
    save_data(inventory, FILES["inventory"])


# ================== 供应商综合评级模型 ==================
def calculate_supplier_rating(supplier_id):
    """
    基于多维度数据计算供应商综合评级
    返回: dict 包含各维度得分、综合得分、星级
    """
    # 获取该供应商的所有报价
    sup_quotes = quotations[quotations["supplier_id"] == supplier_id]
    if sup_quotes.empty:
        return None

    # 1. 交付绩效（30%）：交付评分均值 / 5
    delivery_score = sup_quotes["delivery_score"].mean()
    delivery_norm = delivery_score / 5.0

    # 2. 价格稳定性（20%）：稳定性评分均值 / 5
    stability_score = sup_quotes["stability_score"].mean()
    stability_norm = stability_score / 5.0

    # 3. 价格竞争力（30%）：该供应商报价 vs 同物料市场均价
    price_competitiveness = 0
    for _, row in sup_quotes.iterrows():
        mat_id = row["material_id"]
        mat_avg = quotations[quotations["material_id"] == mat_id]["price"].mean()
        if mat_avg > 0:
            ratio = mat_avg / row["price"] if row["price"] > 0 else 1
            price_competitiveness += min(ratio, 2.0) / 2.0
    price_competitiveness = price_competitiveness / len(sup_quotes) if len(sup_quotes) > 0 else 0.5

    # 4. 订单履约率（20%）：已完成订单 / 总订单
    sup_orders = orders[orders["supplier_id"] == supplier_id]
    if not sup_orders.empty:
        completed = len(sup_orders[sup_orders["status"] == "已完成"])
        fulfillment_rate = completed / len(sup_orders)
    else:
        fulfillment_rate = 0.5

    # 综合得分（加权）
    weights = {"delivery": 0.30, "stability": 0.20, "price": 0.30, "fulfillment": 0.20}
    composite_score = (
            delivery_norm * weights["delivery"] +
            stability_norm * weights["stability"] +
            price_competitiveness * weights["price"] +
            fulfillment_rate * weights["fulfillment"]
    )

    star_rating = 1 + composite_score * 4

    return {
        "delivery_score": round(delivery_score, 2),
        "delivery_norm": round(delivery_norm, 3),
        "stability_score": round(stability_score, 2),
        "stability_norm": round(stability_norm, 3),
        "price_competitiveness": round(price_competitiveness, 3),
        "fulfillment_rate": round(fulfillment_rate, 3),
        "composite_score": round(composite_score, 3),
        "star_rating": round(star_rating, 1)
    }


def update_all_supplier_ratings():
    """为所有供应商重新计算并更新评级"""
    global suppliers
    for idx, row in suppliers.iterrows():
        sid = row["supplier_id"]
        result = calculate_supplier_rating(sid)
        if result:
            suppliers.loc[idx, "rating"] = result["star_rating"]
        else:
            suppliers.loc[idx, "rating"] = 2.5
    save_data(suppliers, FILES["suppliers"])


# ================== 列名显示映射（中文配置） ==================
SUPPLIER_CONFIG = {
    "supplier_id": "供应商ID",
    "name": "名称",
    "contact": "联系人",
    "phone": "电话",
    "rating": "评级"
}

MATERIAL_CONFIG = {
    "material_id": "物料ID",
    "name": "名称",
    "category": "分类",
    "unit": "单位",
    "safety_stock": "安全库存"
}

QUOTATION_CONFIG = {
    "quote_id": "报价ID",
    "material_id": "物料ID",
    "supplier_id": "供应商ID",
    "price": "报价",
    "delivery_score": "交付评分",
    "stability_score": "价格稳定性",
    "quote_date": "报价日期"
}

INVENTORY_CONFIG = {
    "material_id": "物料ID",
    "quantity": "数量",
    "last_updated": "更新时间"
}

ORDER_CONFIG = {
    "order_id": "订单ID",
    "material_id": "物料ID",
    "supplier_id": "供应商ID",
    "quantity": "数量",
    "unit_price": "单价",
    "total_price": "总价",
    "order_date": "下单日期",
    "status": "状态"
}

# ================== 侧边栏导航 ==================
st.sidebar.title("📂 供应链管理平台")
menu = st.sidebar.radio("导航", [
    "📖 使用说明",
    "📊 综合看板",
    "📊 供应商评级看板",
    "🏷️ 供应商管理",
    "📦 物料与库存",
    "💰 采购比价",
    "📋 订单管理",
    "🚨 预警中心",
    "📥 数据导入导出"
])

# ================== 页面：使用说明 ==================
if menu == "📖 使用说明":
    st.title("📖 平台使用指南")
    st.markdown("""
    ### 🎯 欢迎使用供应链全流程管理平台
    本系统支持 **两种数据录入方式**，您可以根据习惯选择：

    ---

    #### 📤 方式一：外部 Excel / CSV 批量导入
    - 在 **“📥 数据导入导出”** 页面，您可以上传预先制作好的 Excel 或 CSV 文件。
    - 支持的表格格式（首行为列名，**必须使用英文列名**）：
        - **供应商**：`supplier_id, name, contact, phone, rating`
        - **物料**：`material_id, name, category, unit, safety_stock`
        - **报价**：`quote_id, material_id, supplier_id, price, delivery_score, stability_score, quote_date`
        - **库存**：`material_id, quantity, last_updated`
        - **订单**：`order_id, material_id, supplier_id, quantity, unit_price, total_price, order_date, status`
    - 上传后系统会**覆盖**原有数据，请谨慎操作。

    ---

    #### ✍️ 方式二：网页内手动录入
    - **供应商管理** → 点击“➕ 添加新供应商”表单
    - **物料与库存** → 点击“➕ 新增物料”表单，并可进行出入库操作
    - **采购比价** → 在报价数据基础上，可一键生成订单
    - **订单管理** → 可更新订单状态
    - **数据管理** → 各页面均提供表格，支持**双击单元格直接编辑**，点击“保存”即可持久化

    ---

    ### ⭐ 供应商评级模型（供应链核心算法）

    供应商评级由系统**自动计算**，基于以下四个维度：

    | 维度 | 权重 | 数据来源 | 说明 |
    | :--- | :--- | :--- | :--- |
    | **交付绩效** | 30% | 报价表 `delivery_score` | 该供应商所有报价的交付评分平均值 |
    | **价格竞争力** | 30% | 报价表 `price` | 该供应商报价 vs 同物料市场均价，越低分越高 |
    | **价格稳定性** | 20% | 报价表 `stability_score` | 该供应商所有报价的价格稳定性平均值 |
    | **订单履约率** | 20% | 订单表 `status` | 已完成订单 / 总订单数（无订单时给中性分） |

    **综合得分 = Σ(各维度归一化得分 × 权重)**，映射为 **1~5 星评级**。

    在 **“📊 供应商评级看板”** 中可以查看每个供应商的详细得分明细。

    ---

    ### 🔄 数据流程概览
    1. 先维护 **供应商** 和 **物料** 基础数据。
    2. 录入 **报价**（关联物料和供应商）→ 系统自动计算供应商评级。
    3. 系统在 **采购比价** 页面自动计算最优方案，并可一键生成 **订单**。
    4. 在 **库存管理** 中更新库存数量。
    5. 所有数据会触发 **预警中心** 的自动监控。

    ---

    ### 💡 小贴士
    - 所有数据均保存在 `data/` 文件夹下的 **CSV 文件** 中，您可以直接用 Excel 编辑这些文件（但注意格式）。
    - 修改 CSV 后，刷新浏览器页面即可生效，无需重启服务。
    - 建议先从 **“数据导入导出”** 下载一份完整数据模板，按模板格式填写后再上传。
    - **添加/修改报价或订单后，记得在“供应商管理”页面点击“重新计算所有供应商评级”以更新星级。**
    """)

# ================== 页面：综合看板 ==================
elif menu == "📊 综合看板":
    st.title("📊 供应链综合看板")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("供应商总数", len(suppliers))
    col2.metric("物料种类", len(materials))
    col3.metric("待处理订单", len(orders[orders["status"] != "已完成"]) if not orders.empty else 0)
    total_inv = inventory["quantity"].sum() if not inventory.empty else 0
    col4.metric("库存总数量", total_inv)

    st.subheader("⚠️ 库存预警（低于安全库存）")
    if not inventory.empty and not materials.empty:
        merged = pd.merge(inventory, materials[["material_id", "name", "safety_stock"]], on="material_id", how="left")
        low_stock = merged[merged["quantity"] < merged["safety_stock"]]
        if not low_stock.empty:
            st.dataframe(low_stock[["name", "quantity", "safety_stock"]], column_config={
                "name": "物料名称",
                "quantity": "当前库存",
                "safety_stock": "安全库存"
            }, use_container_width=True)
        else:
            st.success("所有物料库存充足 ✅")
    else:
        st.info("暂无库存数据")

# ================== 新增页面：供应商评级看板 ==================
elif menu == "📊 供应商评级看板":
    st.title("📊 供应商综合评级看板")
    st.caption("💡 基于交付绩效、价格竞争力、价格稳定性、订单履约率四个维度自动计算综合评级。")

    if suppliers.empty:
        st.warning("暂无供应商数据")
    else:
        rating_data = []
        for _, row in suppliers.iterrows():
            sid = row["supplier_id"]
            result = calculate_supplier_rating(sid)
            if result:
                rating_data.append({
                    "供应商": row["name"],
                    "交付绩效": result["delivery_score"],
                    "价格竞争力": result["price_competitiveness"] * 5,
                    "价格稳定性": result["stability_score"],
                    "订单履约率": result["fulfillment_rate"] * 5,
                    "综合得分": result["composite_score"],
                    "星级": result["star_rating"],
                    "supplier_id": sid
                })
            else:
                rating_data.append({
                    "供应商": row["name"],
                    "交付绩效": 0,
                    "价格竞争力": 0,
                    "价格稳定性": 0,
                    "订单履约率": 0,
                    "综合得分": 0,
                    "星级": 0,
                    "supplier_id": sid
                })

        rating_df = pd.DataFrame(rating_data)

        st.subheader("🏆 供应商星级排名")
        rating_df_sorted = rating_df.sort_values("星级", ascending=False)

        st.dataframe(
            rating_df_sorted[["供应商", "星级", "综合得分", "交付绩效", "价格竞争力", "价格稳定性", "订单履约率"]],
            column_config={
                "供应商": "供应商名称",
                "星级": st.column_config.NumberColumn("⭐ 星级", format="%.1f"),
                "综合得分": st.column_config.NumberColumn("综合得分", format="%.3f"),
                "交付绩效": st.column_config.NumberColumn("交付绩效 (1-5)", format="%.1f"),
                "价格竞争力": st.column_config.NumberColumn("价格竞争力 (1-5)", format="%.1f"),
                "价格稳定性": st.column_config.NumberColumn("价格稳定性 (1-5)", format="%.1f"),
                "订单履约率": st.column_config.NumberColumn("订单履约率 (1-5)", format="%.1f")
            }, use_container_width=True, hide_index=True)

        st.subheader("📊 供应商综合得分对比")
        fig = px.bar(rating_df_sorted, x="供应商", y="综合得分", color="星级",
                     color_continuous_scale="Viridis",
                     title="各供应商综合得分对比",
                     labels={"综合得分": "综合得分 (0-1)", "星级": "星级 (1-5)"})
        fig.update_traces(texttemplate='%{y:.3f}', textposition='outside')
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("📡 供应商能力雷达图（多维度对比）")
        selected_suppliers = st.multiselect(
            "选择要对比的供应商（默认选前3家）",
            options=rating_df["供应商"].tolist(),
            default=rating_df["供应商"].tolist()[:3]
        )

        if selected_suppliers:
            filtered = rating_df[rating_df["供应商"].isin(selected_suppliers)]
            categories = ["交付绩效", "价格竞争力", "价格稳定性", "订单履约率"]
            fig_radar = go.Figure()
            for _, row in filtered.iterrows():
                fig_radar.add_trace(go.Scatterpolar(
                    r=[row["交付绩效"], row["价格竞争力"], row["价格稳定性"], row["订单履约率"]],
                    theta=categories,
                    fill='toself',
                    name=row["供应商"]
                ))
            fig_radar.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
                showlegend=True,
                title="供应商多维度能力对比"
            )
            st.plotly_chart(fig_radar, use_container_width=True)

        with st.expander("📖 评级模型详细说明", expanded=False):
            st.markdown("""
            ### ⭐ 供应商评级模型（供应链专业标准）

            **综合得分 = Σ(各维度归一化得分 × 权重)**，最终映射为 **1~5 星评级**。

            | 维度 | 权重 | 数据来源 | 归一化方法 |
            | :--- | :--- | :--- | :--- |
            | **交付绩效** | 30% | 报价表 `delivery_score` | 得分/5（1-5分映射到0.2-1.0） |
            | **价格竞争力** | 30% | 报价表 `price` | 该供应商报价 vs 同物料市场均价，越低分越高 |
            | **价格稳定性** | 20% | 报价表 `stability_score` | 得分/5（1-5分映射到0.2-1.0） |
            | **订单履约率** | 20% | 订单表 `status` | 已完成/总订单数（无订单时给0.5） |

            **评级映射**：
            - 综合得分 ≥ 0.8 → ⭐⭐⭐⭐⭐ (5星)
            - 综合得分 ≥ 0.6 → ⭐⭐⭐⭐ (4星)
            - 综合得分 ≥ 0.4 → ⭐⭐⭐ (3星)
            - 综合得分 ≥ 0.2 → ⭐⭐ (2星)
            - 综合得分 < 0.2 → ⭐ (1星)
            """)

# ================== 页面：供应商管理 ==================
elif menu == "🏷️ 供应商管理":
    st.title("🏷️ 供应商管理")
    st.caption("💡 可在此处 **手动添加** 新供应商，或通过 **“数据导入导出”** 批量上传 CSV。")

    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🔄 重新计算所有供应商评级", use_container_width=True):
            update_all_supplier_ratings()
            st.success("所有供应商评级已更新！")
            st.rerun()

    with st.expander("➕ 添加新供应商", expanded=False):
        with st.form("add_supplier"):
            name = st.text_input("供应商名称")
            contact = st.text_input("联系人")
            phone = st.text_input("电话")
            submitted = st.form_submit_button("添加")
            if submitted and name:
                new_id = suppliers["supplier_id"].max() + 1 if not suppliers.empty else 1
                new_row = pd.DataFrame(
                    {"supplier_id": [new_id], "name": [name], "contact": [contact], "phone": [phone], "rating": [2.5]})
                suppliers = pd.concat([suppliers, new_row], ignore_index=True)
                save_data(suppliers, FILES["suppliers"])
                st.success(f"供应商 {name} 已添加，请录入报价数据后重新计算评级")
                st.rerun()

    st.subheader("现有供应商列表")
    if not suppliers.empty:
        edited_suppliers = st.data_editor(suppliers, column_config=SUPPLIER_CONFIG, num_rows="dynamic",
                                          use_container_width=True, key="supplier_edit")
        if st.button("💾 保存供应商修改"):
            save_data(edited_suppliers, FILES["suppliers"])
            st.success("更新成功")
            st.rerun()
    else:
        st.info("暂无供应商")

# ================== 页面：物料与库存 ==================
elif menu == "📦 物料与库存":
    st.title("📦 物料与库存管理")
    st.caption("💡 可在此处 **手动新增物料** 或 **出入库操作**，也可通过 “数据导入导出” 批量更新。")
    tab1, tab2 = st.tabs(["📋 物料列表", "📦 库存操作"])

    with tab1:
        with st.expander("➕ 新增物料"):
            with st.form("add_material"):
                name = st.text_input("物料名称")
                category = st.text_input("分类")
                unit = st.text_input("单位")
                safety = st.number_input("安全库存", min_value=0, step=1, value=50)
                submitted = st.form_submit_button("添加物料")
                if submitted and name:
                    new_id = materials["material_id"].max() + 1 if not materials.empty else 1
                    new_row = pd.DataFrame(
                        {"material_id": [new_id], "name": [name], "category": [category], "unit": [unit],
                         "safety_stock": [safety]})
                    materials = pd.concat([materials, new_row], ignore_index=True)
                    save_data(materials, FILES["materials"])
                    update_inventory(new_id, 0)
                    st.success("物料已添加")
                    st.rerun()
        st.subheader("物料清单")
        if not materials.empty:
            st.dataframe(materials, column_config=MATERIAL_CONFIG, use_container_width=True)
        else:
            st.info("暂无物料")

    with tab2:
        st.subheader("📦 出入库操作")
        if not materials.empty:
            material_options = {row["material_id"]: row["name"] for _, row in materials.iterrows()}
            mid = st.selectbox("选择物料", options=list(material_options.keys()),
                               format_func=lambda x: material_options[x])
            current_qty = get_inventory(mid)
            st.metric("当前库存", current_qty)

            col1, col2 = st.columns(2)
            with col1:
                in_qty = st.number_input("入库数量", min_value=0, step=1, value=0)
                if st.button("➕ 入库"):
                    new_qty = current_qty + in_qty
                    update_inventory(mid, new_qty)
                    st.success(f"入库 {in_qty} 成功，当前库存 {new_qty}")
                    st.rerun()
            with col2:
                out_qty = st.number_input("出库数量", min_value=0, step=1, value=0)
                if st.button("➖ 出库"):
                    if out_qty <= current_qty:
                        new_qty = current_qty - out_qty
                        update_inventory(mid, new_qty)
                        st.success(f"出库 {out_qty} 成功，当前库存 {new_qty}")
                        st.rerun()
                    else:
                        st.error("库存不足，无法出库")
        else:
            st.warning("请先添加物料")

# ================== 页面：采购比价 ==================
elif menu == "💰 采购比价":
    st.title("💰 智能采购比价")
    st.caption("💡 系统根据报价数据自动比价，您也可以手动录入新报价（需在“数据导入导出”中上传或直接编辑CSV）。")
    if quotations.empty or materials.empty:
        st.warning("请先录入报价和物料信息")
    else:
        merged = pd.merge(quotations, materials[["material_id", "name"]], on="material_id", how="left")
        merged = pd.merge(merged, suppliers[["supplier_id", "name"]], left_on="supplier_id", right_on="supplier_id",
                          suffixes=("_mat", "_sup"))
        merged.rename(columns={"name_mat": "物料", "name_sup": "供应商"}, inplace=True)

        idx_min = merged.groupby("material_id")["price"].idxmin()
        best = merged.loc[idx_min].reset_index(drop=True)

        col1, col2 = st.columns([2, 1])
        with col1:
            st.subheader("🏆 最优采购方案")
            st.dataframe(best[["物料", "供应商", "price", "delivery_score", "stability_score"]],
                         column_config={
                             "price": "报价",
                             "delivery_score": "交付评分",
                             "stability_score": "价格稳定性"
                         }, use_container_width=True)
        with col2:
            total_cost = best["price"].sum()
            st.metric("总采购成本", f"¥ {total_cost:.2f}")

        fig = px.bar(merged, x="物料", y="price", color="供应商", barmode="group", title="各物料供应商报价对比")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("📋 生成采购订单")
        if st.button("📝 从最优方案生成订单"):
            if not best.empty:
                new_orders = []
                for _, row in best.iterrows():
                    mat_id = row["material_id"]
                    safety = materials[materials["material_id"] == mat_id]["safety_stock"].values[
                        0] if not materials.empty else 50
                    qty = safety * 2
                    unit_price = row["price"]
                    total = qty * unit_price
                    order_id = orders["order_id"].max() + 1 if not orders.empty else 1
                    new_orders.append({
                        "order_id": order_id,
                        "material_id": mat_id,
                        "supplier_id": row["supplier_id"],
                        "quantity": qty,
                        "unit_price": unit_price,
                        "total_price": total,
                        "order_date": datetime.today().strftime("%Y-%m-%d"),
                        "status": "待审核"
                    })
                new_df = pd.DataFrame(new_orders)
                orders = pd.concat([orders, new_df], ignore_index=True)
                save_data(orders, FILES["orders"])
                st.success(f"已生成 {len(new_orders)} 个订单，请前往订单管理查看")
                st.rerun()

# ================== 页面：订单管理 ==================
elif menu == "📋 订单管理":
    st.title("📋 采购订单管理")
    st.caption("💡 订单状态可在此手动更新，也可通过“数据导入导出”批量导入历史订单。")
    if orders.empty:
        st.info("暂无订单")
    else:
        orders_display = orders.copy()
        orders_display["物料"] = orders_display["material_id"].apply(get_material_name)
        orders_display["供应商"] = orders_display["supplier_id"].apply(get_supplier_name)
        st.dataframe(orders_display[["order_id", "物料", "供应商", "quantity", "total_price", "status"]],
                     column_config={
                         "order_id": "订单ID",
                         "quantity": "数量",
                         "total_price": "总价",
                         "status": "状态"
                     }, use_container_width=True)

        st.subheader("更新订单状态")
        order_id = st.selectbox("选择订单", options=orders["order_id"].tolist() if not orders.empty else [])
        if order_id:
            current_status = orders[orders["order_id"] == order_id]["status"].values[0]
            new_status = st.selectbox("新状态", ["待审核", "已批准", "已发货", "已完成"],
                                      index=["待审核", "已批准", "已发货", "已完成"].index(current_status))
            if st.button("更新状态"):
                orders.loc[orders["order_id"] == order_id, "status"] = new_status
                save_data(orders, FILES["orders"])
                st.success("状态已更新")
                st.rerun()

# ================== 页面：预警中心 ==================
elif menu == "🚨 预警中心":
    st.title("🚨 供应链预警中心")

    st.subheader("📉 库存预警")
    if not inventory.empty and not materials.empty:
        merged = pd.merge(inventory, materials[["material_id", "name", "safety_stock"]], on="material_id", how="left")
        low_stock = merged[merged["quantity"] < merged["safety_stock"]]
        if not low_stock.empty:
            st.warning("以下物料库存低于安全库存：")
            st.dataframe(low_stock[["name", "quantity", "safety_stock"]], column_config={
                "name": "物料名称",
                "quantity": "当前库存",
                "safety_stock": "安全库存"
            }, use_container_width=True)
        else:
            st.success("所有物料库存正常 ✅")

    st.subheader("🏷️ 供应商评级预警")
    low_rating = suppliers[suppliers["rating"] < 3.0]
    if not low_rating.empty:
        st.error("以下供应商评级低于3分，建议关注：")
        st.dataframe(low_rating[["name", "rating"]], column_config={
            "name": "供应商名称",
            "rating": "当前评级"
        }, use_container_width=True)
    else:
        st.success("所有供应商评级良好 ✅")

    st.subheader("💰 价格异常预警")
    if not quotations.empty:
        merged = pd.merge(quotations, materials[["material_id", "name"]], on="material_id", how="left")
        price_stats = merged.groupby("material_id")["price"].agg(["max", "min", "mean"]).reset_index()
        price_stats["波动率"] = (price_stats["max"] - price_stats["min"]) / price_stats["mean"]
        high_vol = price_stats[price_stats["波动率"] > 0.3]
        if not high_vol.empty:
            high_vol["物料"] = high_vol["material_id"].apply(get_material_name)
            st.warning("以下物料供应商报价差异超过30%，建议重新询价：")
            st.dataframe(high_vol[["物料", "min", "max", "mean"]], column_config={
                "物料": "物料名称",
                "min": "最低报价",
                "max": "最高报价",
                "mean": "平均报价"
            }, use_container_width=True)
        else:
            st.success("所有物料价格波动在正常范围 ✅")

# ================== 页面：数据导入导出 ==================
# ================== 页面：数据导入导出 ==================
elif menu == "📥 数据导入导出":
    st.title("📥 数据导入导出")
    st.subheader("📤 导出所有数据为Excel")
    st.caption("点击以下按钮可下载当前系统的全部数据（含所有表）。")
    if st.button("生成完整数据导出"):
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            suppliers.to_excel(writer, sheet_name="供应商", index=False)
            materials.to_excel(writer, sheet_name="物料", index=False)
            quotations.to_excel(writer, sheet_name="报价", index=False)
            inventory.to_excel(writer, sheet_name="库存", index=False)
            orders.to_excel(writer, sheet_name="订单", index=False)
        st.download_button(
            label="⬇️ 下载完整数据包 (Excel)",
            data=output.getvalue(),
            file_name=f"供应链数据_{datetime.today().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    st.divider()

    st.subheader("📥 批量导入数据（支持 Excel / CSV，含多 Sheet）")
    st.markdown("""
    **导入说明**：
    - 支持上传 **Excel（.xlsx / .xls）** 或 **CSV** 格式文件。
    - 如果上传的是 **Excel 文件**，系统会列出所有 Sheet，由您**选择要导入哪一个**。
    - 文件必须包含正确的**英文列名**（首行），例如：`supplier_id, name, contact, phone, rating`。
    - 目前支持导入 **供应商、物料、报价、库存、订单** 五种数据。
    - 系统会 **覆盖** 原有同类型的数据，请谨慎操作。
    """)

    uploaded_file = st.file_uploader("选择文件（Excel 或 CSV）", type=["xlsx", "xls", "csv"])

    if uploaded_file:
        try:
            file_extension = uploaded_file.name.split('.')[-1].lower()

            # ---------- CSV 文件：直接读取 ----------
            if file_extension == 'csv':
                df_upload = pd.read_csv(uploaded_file)
                st.subheader("📋 预览上传数据（前5行）")
                st.dataframe(df_upload.head(), use_container_width=True)

                cols = df_upload.columns.tolist()

                # 修复后的识别顺序：先特殊，后通用
                if "order_id" in cols and "material_id" in cols and "supplier_id" in cols:
                    detected_type = "订单"
                elif "quote_id" in cols and "material_id" in cols and "supplier_id" in cols:
                    detected_type = "报价"
                elif "supplier_id" in cols and "name" in cols and "contact" in cols:
                    detected_type = "供应商"
                elif "material_id" in cols and "name" in cols and "category" in cols:
                    detected_type = "物料"
                elif "material_id" in cols and "quantity" in cols:
                    detected_type = "库存"
                else:
                    detected_type = None

                if detected_type:
                    st.success(f"✅ 识别为【{detected_type}】数据，共 {len(df_upload)} 行")
                    if st.button(f"确认导入 {detected_type} 数据（将覆盖现有数据）"):
                        if detected_type == "供应商":
                            save_data(df_upload, FILES["suppliers"])
                        elif detected_type == "物料":
                            save_data(df_upload, FILES["materials"])
                        elif detected_type == "报价":
                            save_data(df_upload, FILES["quotations"])
                        elif detected_type == "库存":
                            save_data(df_upload, FILES["inventory"])
                        elif detected_type == "订单":
                            save_data(df_upload, FILES["orders"])
                        st.success(f"✅ {detected_type} 数据导入成功！请刷新页面查看。")
                        st.rerun()
                else:
                    st.warning("⚠️ 无法自动识别数据类型，请检查列名。")

            # ---------- Excel 文件：读取所有 Sheet ----------
            else:
                excel_file = pd.ExcelFile(uploaded_file)
                sheet_names = excel_file.sheet_names

                st.info(f"📄 该 Excel 文件包含 {len(sheet_names)} 个 Sheet：{', '.join(sheet_names)}")

                selected_sheet = st.selectbox("请选择要导入的 Sheet", sheet_names)

                if selected_sheet:
                    df_upload = pd.read_excel(uploaded_file, sheet_name=selected_sheet, engine='openpyxl')

                    st.subheader(f"📋 预览 【{selected_sheet}】 数据（前5行）")
                    st.dataframe(df_upload.head(), use_container_width=True)

                    cols = df_upload.columns.tolist()

                    # 修复后的识别顺序：先特殊，后通用
                    if "order_id" in cols and "material_id" in cols and "supplier_id" in cols:
                        detected_type = "订单"
                    elif "quote_id" in cols and "material_id" in cols and "supplier_id" in cols:
                        detected_type = "报价"
                    elif "supplier_id" in cols and "name" in cols and "contact" in cols:
                        detected_type = "供应商"
                    elif "material_id" in cols and "name" in cols and "category" in cols:
                        detected_type = "物料"
                    elif "material_id" in cols and "quantity" in cols:
                        detected_type = "库存"
                    else:
                        detected_type = None

                    if detected_type:
                        st.success(f"✅ 识别为【{detected_type}】数据，共 {len(df_upload)} 行")

                        with st.expander("📊 查看完整数据预览", expanded=False):
                            st.dataframe(df_upload, use_container_width=True)

                        if st.button(f"✅ 确认导入 【{selected_sheet}】 到 【{detected_type}】 （将覆盖现有数据）"):
                            if detected_type == "供应商":
                                save_data(df_upload, FILES["suppliers"])
                            elif detected_type == "物料":
                                save_data(df_upload, FILES["materials"])
                            elif detected_type == "报价":
                                save_data(df_upload, FILES["quotations"])
                            elif detected_type == "库存":
                                save_data(df_upload, FILES["inventory"])
                            elif detected_type == "订单":
                                save_data(df_upload, FILES["orders"])
                            st.success(f"✅ {detected_type} 数据导入成功！请刷新页面查看。")
                            st.balloons()
                            st.rerun()
                    else:
                        st.warning(f"⚠️ 无法识别 【{selected_sheet}】 的数据类型。请确保列名与系统要求一致。")

        except Exception as e:
            st.error(f"❌ 读取文件失败：{e}")