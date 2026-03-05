import streamlit as st
import pandas as pd

# 设置页面为宽屏模式，方便查看表格
st.set_page_config(layout="wide", page_title="风险点数据打标工具")

st.title("🛍️ 商品风险点数据打标与可视化")

# 1. 提取“成人用品”的末级风险点作为下拉框候选集
@st.cache_data
def get_candidate_labels():
    try:
        # 从全部数据中提取一级风险点为“成人用品”的所有末级风险点
        df_all = pd.read_csv("results_classified.xlsx - 全部数据.csv")
        adult_labels = df_all[df_all['一级风险点'] == '成人用品']['末级风险点名称'].dropna().unique().tolist()
        return adult_labels
    except Exception as e:
        st.error(f"加载全部数据失败，请检查文件路径: {e}")
        return []

candidates = get_candidate_labels()

# 2. 初始化或加载需要打标的数据 (使用 session_state 保持修改状态)
if 'df' not in st.session_state:
    try:
        # 这里默认加载成人用品的切片数据进行打标
        df = pd.read_csv("results_classified.xlsx - 成人用品.csv")
        
        # 新增一列用于人工打标，默认填充原算法的识别结果
        if '人工确认_末级风险点' not in df.columns:
            df['人工确认_末级风险点'] = df['末级风险点名称']
            
        st.session_state.df = df
    except Exception as e:
        st.error(f"加载待打标数据失败: {e}")
        st.stop()

# 3. 顶部工具栏：统计信息与导出按钮
col1, col2 = st.columns([8, 2])
with col1:
    st.markdown(f"**当前数据总量:** `{len(st.session_state.df)}` 条 | **候选标签数量:** `{len(candidates)}` 个")
with col2:
    # 随时可点击的导出按钮 (使用 utf-8-sig 防止 Excel 打开中文乱码)
    csv_data = st.session_state.df.to_csv(index=False).encode('utf-8-sig')
    st.download_button(
        label="📥 导出打标结果 (CSV)",
        data=csv_data,
        file_name="labeled_adult_products.csv",
        mime="text/csv",
        use_container_width=True
    )

st.divider()

# 4. 可视化与打标交互区域
st.info("💡 **操作提示**：在表格的 **最后一列** 双击单元格即可通过下拉框修改标签。表格支持拖拽列宽和排序。")

# 使用 st.data_editor 渲染带有图片和下拉框的可编辑表格
edited_df = st.data_editor(
    st.session_state.df,
    use_container_width=True,
    height=750,  # 固定高度，内部支持滚动
    column_config={
        "url": st.column_config.ImageColumn(
            "商品图片", 
            help="图片预览"
        ),
        "人工确认_末级风险点": st.column_config.SelectboxColumn(
            "🎯 人工确认_末级风险点",
            help="确认或修改当前的末级风险点",
            options=candidates,
            required=True,
        ),
        # 隐藏算法 trace 相关的冗长列，保持表格清爽 (可选)
        "trace_info": None, 
        "limitBanQwen": None,
        "CV-baby-adu-weapon": None
    },
    # 冻结原始数据列，防止误修改，只允许修改我们新增的打标列
    disabled=["title", "url", "goods_cate", "finalRiskPointId", "一级风险点", "末级风险点名称"],
    hide_index=True,
)

# 实时将表格的修改更新到 session_state 中，确保点击导出时是最新数据
st.session_state.df = edited_df