import streamlit as st
import pandas as pd
import io

# 设置页面配置
st.set_page_config(layout="wide", page_title="Excel打标工具")

st.title("🏷️ Excel打标工具")

# 1. 文件上传模块
uploaded_file = st.file_uploader("请上传需要打标的 Excel 或 CSV 文件", type=["csv", "xlsx"])

# 只有在上传了文件后，才显示后续的打标界面
if uploaded_file is not None:
    
    # 2. 读取文件并初始化 session_state
    # 使用文件名作为标识，如果上传了新文件，则重新加载数据
    if 'current_file' not in st.session_state or st.session_state.current_file != uploaded_file.name:
        try:
            # 兼容 CSV 和 Excel
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            # 自动新增用于人工确认的列
            if '末级风险点名称' in df.columns and '人工确认_末级风险点' not in df.columns:
                df['人工确认_末级风险点'] = df['末级风险点名称']
            
            # 新增打标状态列
            if '已确认' not in df.columns:
                df['已确认'] = False
                
            # 将数据和文件名存入 session_state
            st.session_state.df = df
            st.session_state.current_file = uploaded_file.name
            
        except Exception as e:
            st.error(f"文件读取失败，请检查文件格式: {e}")
            st.stop()

    # 3. 动态提取候选集
    # 直接从上传的数据中提取候选的末级风险点
    if '末级风险点名称' in st.session_state.df.columns:
        candidates = st.session_state.df['末级风险点名称'].dropna().unique().tolist()
    else:
        candidates = ["请先确保数据包含'末级风险点名称'列"]
        st.warning("⚠️ 找不到 '末级风险点名称' 列，下拉框候选集可能为空。")

    st.divider()

    # 4. 侧边栏：筛选控制
    with st.sidebar:
        st.header("🔍 数据筛选与控制")
        show_unconfirmed_only = st.checkbox("✅ 只显示【未确认】的数据", value=False)
        
        if '末级风险点名称' in st.session_state.df.columns:
            original_labels = st.session_state.df['末级风险点名称'].dropna().unique().tolist()
            selected_labels = st.multiselect("🏷️ 按原【末级风险点】筛选", options=original_labels, default=[])
        else:
            selected_labels = []

    # 5. 过滤当前视图
    view_df = st.session_state.df.copy()
    if show_unconfirmed_only:
        view_df = view_df[~view_df['已确认']]
    if selected_labels:
        view_df = view_df[view_df['末级风险点名称'].isin(selected_labels)]

    # 6. 顶部进度与导出按钮
    total_cnt = len(st.session_state.df)
    confirmed_cnt = st.session_state.df['已确认'].sum()
    
    col1, col2 = st.columns([8, 2])
    with col1:
        st.markdown(f"**总进度:** `{confirmed_cnt} / {total_cnt}` | **当前视图:** `{len(view_df)}` 条")
        st.progress(confirmed_cnt / total_cnt if total_cnt > 0 else 0)
    with col2:
        # 随时点击导出：将最新状态的 dataframe 转换为 CSV 字节流
        csv_buffer = st.session_state.df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 下载最新打标结果 (CSV)",
            data=csv_buffer,
            file_name=f"labeled_{uploaded_file.name.split('.')[0]}.csv",
            mime="text/csv",
            use_container_width=True
        )

    # 7. 可视化与打标交互表格
    edited_view = st.data_editor(
        view_df,
        use_container_width=True,
        height=700,
        column_config={
            "已确认": st.column_config.CheckboxColumn("✅ 已确认", default=False),
            "url": st.column_config.ImageColumn("商品图片预览"),
            "人工确认_末级风险点": st.column_config.SelectboxColumn(
                "🎯 人工确认_末级风险点",
                options=candidates,
                required=True,
            ),
            # 隐藏不需要人工审核的算法特征列，保持界面清爽
            "trace_info": None, 
            "limitBanQwen": None,
            "CV-baby-adu-weapon": None
        },
        disabled=["title", "url", "goods_cate", "finalRiskPointId", "一级风险点", "末级风险点名称"],
        hide_index=True,
    )

    # 8. 状态同步：将表格的修改写回 session_state
    changed = False
    for col in ['已确认', '人工确认_末级风险点']:
        if not edited_view[col].equals(view_df[col]):
            st.session_state.df.loc[edited_view.index, col] = edited_view[col]
            changed = True

    # 如果开启了沉浸模式且数据有变更，立刻刷新页面移除已确认数据
    if changed and show_unconfirmed_only:
        st.rerun()

else:
    # 初始页面提示
    st.info("👆 请先在上方拖拽或浏览上传你的数据文件（支持 .csv 或 .xlsx 格式）。")