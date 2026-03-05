import streamlit as st
import pandas as pd
import math

# 设置页面配置（宽屏展示，腾出更多空间给图片）
st.set_page_config(layout="wide", page_title="Excel打标工具")
st.title("🏷️ Excel打标工具 (分页 & 级联筛选版)")

# 1. 文件上传模块
uploaded_file = st.file_uploader("请上传需要打标的 Excel 或 CSV 文件", type=["csv", "xlsx"])

if uploaded_file is not None:
    # 2. 读取文件并初始化 session_state
    if 'current_file' not in st.session_state or st.session_state.current_file != uploaded_file.name:
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            if '末级风险点名称' in df.columns and '人工确认_末级风险点' not in df.columns:
                df['人工确认_末级风险点'] = df['末级风险点名称']
            
            if '已确认' not in df.columns:
                df['已确认'] = False
                
            st.session_state.df = df
            st.session_state.current_file = uploaded_file.name
            st.session_state.current_page = 1  # 上传新文件时重置页码
        except Exception as e:
            st.error(f"文件读取失败: {e}")
            st.stop()

    df = st.session_state.df

    # 3. 侧边栏：筛选与分页控制
    with st.sidebar:
        st.header("🔍 数据筛选")
        show_unconfirmed_only = st.checkbox("✅ 只显示【未确认】的数据", value=False)
        
        # --- 新增：一级风险点筛选 ---
        if '一级风险点' in df.columns:
            l1_options = df['一级风险点'].dropna().unique().tolist()
            selected_l1 = st.multiselect("🗂️ 筛选原【一级风险点】", options=l1_options, default=[])
        else:
            selected_l1 = []

        # 视图初步过滤
        view_df = df.copy()
        if show_unconfirmed_only:
            view_df = view_df[~view_df['已确认']]
        if selected_l1:
            view_df = view_df[view_df['一级风险点'].isin(selected_l1)]

        # --- 联动筛选：末级风险点 ---
        if '末级风险点名称' in view_df.columns:
            l2_options = view_df['末级风险点名称'].dropna().unique().tolist()
            selected_l2 = st.multiselect("🏷️ 筛选原【末级风险点】", options=l2_options, default=[])
        else:
            selected_l2 = []

        if selected_l2:
            view_df = view_df[view_df['末级风险点名称'].isin(selected_l2)]

        st.divider()
        st.header("📄 分页设置")
        # 允许你自定义每页看几条数据，默认20条
        page_size = st.number_input("每页显示条数", min_value=5, max_value=200, value=20, step=5)

    # 动态生成下拉框打标候选集（根据你筛选的一级风险点动态变化，防止选项太多）
    if selected_l1:
        candidates = df[df['一级风险点'].isin(selected_l1)]['末级风险点名称'].dropna().unique().tolist()
    else:
        candidates = df['末级风险点名称'].dropna().unique().tolist() if '末级风险点名称' in df.columns else []

    # 4. 顶部进度与导出按钮
    total_cnt = len(df)
    confirmed_cnt = df['已确认'].sum()
    
    col1, col2 = st.columns([8, 2])
    with col1:
        st.markdown(f"**总进度:** `{confirmed_cnt} / {total_cnt}` | **当前筛选结果:** `{len(view_df)}` 条")
        st.progress(confirmed_cnt / total_cnt if total_cnt > 0 else 0)
    with col2:
        csv_buffer = df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 下载最新打标结果 (CSV)",
            data=csv_buffer,
            file_name=f"labeled_{uploaded_file.name.split('.')[0]}.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.divider()

    # 5. 分页逻辑与控件
    total_items = len(view_df)
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 1

    # 越界保护（防止筛选后数据变少导致页码越界）
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 1
    if st.session_state.current_page > total_pages:
        st.session_state.current_page = total_pages
    if st.session_state.current_page < 1:
        st.session_state.current_page = 1

    # 上一页 / 下一页 按钮布局
    page_col1, page_col2, page_col3 = st.columns([1, 8, 1])
    with page_col1:
        if st.button("⬅️ 上一页", disabled=(st.session_state.current_page == 1)):
            st.session_state.current_page -= 1
            st.rerun()
    with page_col2:
        st.markdown(f"<div style='text-align: center; margin-top: 5px;'>第 <b>{st.session_state.current_page}</b> 页 / 共 <b>{total_pages}</b> 页</div>", unsafe_allow_html=True)
    with page_col3:
        if st.button("下一页 ➡️", disabled=(st.session_state.current_page == total_pages)):
            st.session_state.current_page += 1
            st.rerun()

    # 截取当前页的数据
    start_idx = (st.session_state.current_page - 1) * page_size
    end_idx = start_idx + page_size
    page_df = view_df.iloc[start_idx:end_idx]

    # 6. 可视化与打标交互表格
    edited_page = st.data_editor(
        page_df,
        use_container_width=True,
        # 不设置固定 height，让表格高度根据你的图片大小和每页条数自适应伸缩
        column_config={
            "已确认": st.column_config.CheckboxColumn("✅ 已确认", default=False),
            # width="large" 让 Streamlit 渲染出比之前大得多的图片预览，清晰度直接拉满
            "url": st.column_config.ImageColumn("商品图片预览", width="large"), 
            "人工确认_末级风险点": st.column_config.SelectboxColumn(
                "🎯 人工确认_末级风险点",
                options=candidates,
                required=True,
            ),
            # 隐藏杂项列以防表格太宽影响图片显示
            "trace_info": None, 
            "limitBanQwen": None,
            "CV-baby-adu-weapon": None,
            "检测出有问题的skc": None,
            "算法自查(diff)": None,
            "是否有风险": None,
            "风险点打标准确性": None,
        },
        disabled=["title", "url", "goods_cate", "finalRiskPointId", "一级风险点", "末级风险点名称"],
        hide_index=True,
    )

    # 7. 状态同步：将当前页表格的修改精准写回全局 session_state
    changed = False
    for idx in edited_page.index:
        for col in ['已确认', '人工确认_末级风险点']:
            # 对比当前页原始数据和修改后的数据
            if page_df.at[idx, col] != edited_page.at[idx, col]:
                st.session_state.df.at[idx, col] = edited_page.at[idx, col]
                changed = True

    # 沉浸模式下打标后刷新，当前行会立刻从本页消失，下方数据自动补齐
    if changed and show_unconfirmed_only:
        st.rerun()

else:
    st.info("👆 请先在上方拖拽或浏览上传你的数据文件（支持 .csv 或 .xlsx 格式）。")