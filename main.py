import streamlit as st
import time
import pdfplumber
import pandas as pd
from datetime import datetime
from agent import FinancialResearchAssistant

st.set_page_config(
    page_title="智能体赋能投研决策系统",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp { background-color: #f8fafc; }
    .diag-card { 
        background: white; 
        padding: 20px; 
        border-radius: 15px; 
        border-left: 5px solid #4f46e5;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .source-tag { 
        background: #e0e7ff; 
        color: #4338ca; 
        padding: 2px 8px; 
        border-radius: 5px; 
        font-size: 0.8em; 
        font-weight: bold;
    }
    a.header-anchor { display: none !important; }
    .stProgress > div > div { background-color: #4f46e5; }
    .stChatMessage { border-radius: 10px; padding: 1rem; margin-bottom: 0.8rem; }
    .stButton>button { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

if "agent" not in st.session_state:
    st.session_state.agent = FinancialResearchAssistant()
if "msgs" not in st.session_state:
    st.session_state.msgs = []
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = datetime.now()

ai = st.session_state.agent

st.title("📊 企业运营分析与决策支持应用系统")
st.caption("2026年中国大学生计算机设计大赛参赛作品")

tabs = st.tabs([
    "🏗️ 智能体工作台",
    "📈 运营评估与诊断",
    "💬 智能问数服务",
    "📜 历史档案",
    "⚙️ 管理后台"
])

# ====================== TAB 1: 智能体工作台 ======================
with tabs[0]:
    col_input, col_output = st.columns([1, 2], gap="large")

    with col_input:
        st.subheader("多源数据整合")
        text_input = st.text_area("文本输入", height=150, placeholder="请输入企业运营相关文本数据（如财务报告、行业分析、新闻资讯等）...")
        file_uploader = st.file_uploader("上传 PDF/Excel 证据源", type=["pdf", "xlsx"], help="支持PDF文档和Excel表格格式的文件上传")

        if st.button("🚀 执行归因分析与研判", use_container_width=True, type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            try:
                progress_bar.progress(10)
                status_text.text("正在初始化分析任务...")
                time.sleep(0.2)
                source_meta = "纯文本输入"
                combined_data = text_input.strip()

                if file_uploader:
                    source_meta = file_uploader.name
                    progress_bar.progress(30)
                    status_text.text(f"正在解析文件：{file_uploader.name}")
                    file_uploader.seek(0)
                    if file_uploader.type == "application/pdf":
                        with pdfplumber.open(file_uploader) as pdf:
                            pdf_text = "\n".join([p.extract_text() or "" for p in pdf.pages])
                        combined_data += "\n【PDF内容】\n" + pdf_text
                    else:
                        df = pd.read_excel(file_uploader)
                        combined_data += "\n【表格数据】\n" + df.to_string()
                    progress_bar.progress(60)
                    status_text.text("文件解析完成，准备交由智能体研判...")
                    time.sleep(0.2)

                if not combined_data:
                    progress_bar.empty()
                    status_text.empty()
                    st.warning("⚠️ 未检测到有效数据，请输入文本或上传有效文件")
                    st.stop()

                progress_bar.progress(70)
                status_text.text("🧠 智能体深度分析中...")
                analysis_ok = ai.feed(combined_data, source_name=source_meta)

                if analysis_ok:
                    progress_bar.progress(100)
                    status_text.text("✅ 分析完成！")
                    time.sleep(0.3)
                    st.success(ai.last_feed_result)
                    st.session_state.last_refresh = datetime.now()
                    progress_bar.empty()
                    status_text.empty()
                    st.rerun()
                else:
                    raise Exception("智能体分析返回异常结果")

            except Exception as e:
                progress_bar.empty()
                status_text.empty()
                st.error(f"❌ 分析过程出错：{str(e)}")
                st.info("💡 建议：检查文件格式是否正确，或稍后重试")

    with col_output:
        st.subheader("趋势研判与来源核验")
        current_data = ai.db.get("current", {})
        trend_analysis = current_data.get("trend", "")
        attribution_data = ai.db.get("attribution", [])

        if trend_analysis and trend_analysis != "待数据接入":
            st.info(f"📈 {trend_analysis}")
            st.markdown("##### 🔗 逻辑链与核验依据")
            if attribution_data:
                for idx, attr in enumerate(attribution_data, 1):
                    with st.container(border=True):
                        source = attr.get("source", "未知来源")
                        content = attr.get("content", "无内容")
                        st.markdown(f"<span class='source-tag'>依据 {idx}：{source}</span>", unsafe_allow_html=True)
                        st.write(content)
            else:
                st.warning("⚠️ 暂无核验依据数据")
        else:
            st.info("ℹ️ 等待数据接入...请在左侧输入文本或上传文件后执行分析")

# ====================== TAB 2: 运营评估与诊断 ======================
with tabs[1]:
    st.subheader("适配领域特性的评估体系")
    diag_results = ai.db.get("diag_results", {})
    if diag_results.get("dupont"):
        col_dupont, col_zscore = st.columns(2, gap="medium")
        with col_dupont:
            st.markdown("<div class='diag-card'><h4>📊 杜邦分析法</h4>", unsafe_allow_html=True)
            dupont_data = diag_results["dupont"]
            dupont_df = pd.DataFrame(list(dupont_data.items()), columns=["指标", "数值"])
            for idx, row in dupont_df.iterrows():
                try:
                    val = float(row["数值"])
                    dupont_df.at[idx, "数值"] = f"{val:.4f}" if val < 1 else f"{val:.2f}"
                except:
                    pass
            st.table(dupont_df)
            st.markdown("</div>", unsafe_allow_html=True)

        with col_zscore:
            st.markdown("<div class='diag-card'><h4>📉 Z-Score 风险模型</h4>", unsafe_allow_html=True)
            z_score = diag_results.get("z_score", "N/A")
            if z_score != "N/A":
                try:
                    score_float = float(z_score)
                    if score_float > 2.99:
                        level = "🟢 安全区域"
                        progress_val = min(score_float / 5, 1.0)
                    elif 1.81 <= score_float <= 2.99:
                        level = "🟡 灰色预警"
                        progress_val = score_float / 5
                    else:
                        level = "🔴 破产风险"
                        progress_val = max(score_float / 5, 0.0)
                    st.metric("风险分值", f"{score_float:.2f}", delta=level)
                    st.progress(min(max(progress_val, 0.0), 1.0))
                except:
                    st.metric("风险分值", "数据异常")
            else:
                st.metric("风险分值", "数据不足")
                st.caption("⚠️ 源文本未能提供完整财务指标矩阵，系统主动阻断计算以避免模型幻觉推演。")
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.subheader("💡 综合诊断总结")
        st.info(diag_results.get("summary", "暂无总结"))
    else:
        st.warning("⚠️ 请先在【智能体工作台】输入数据并执行分析")
        st.markdown("""
        <div style='background: #fef3c7; padding: 15px; border-radius: 8px; margin-top: 20px;'>
            <h4 style='color: #92400e; margin: 0 0 10px 0;'>📋 诊断说明</h4>
            <ul style='color: #92400e; margin: 0; padding-left: 20px;'>
                <li>杜邦分析法：分析企业盈利能力、营运能力和偿债能力</li>
                <li>Z-Score模型：评估企业财务风险和破产概率</li>
                <li>需提供完整的财务数据以获得准确的诊断结果</li>
            </ul>
        </div>""", unsafe_allow_html=True)

# ====================== TAB 3: 智能问数服务 ======================
# ====================== TAB 3: 智能问数服务 ======================
with tabs[2]:
    st.subheader("需求澄清与多轮问数")
    st.caption("可查询：财务指标变动、风险点、依据详情、趋势逻辑等")

    # 显示聊天历史
    for msg in st.session_state.msgs:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # 聊天输入框
    if prompt := st.chat_input("请输入您的问题（例如：杜邦分析的核心指标有哪些？）"):
        # 添加用户消息
        st.session_state.msgs.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        # 处理回答
        with st.chat_message("assistant"):
            progress_bar = st.progress(50)
            status_text = st.empty()
            status_text.text("系统检索知识库并分析中...")

            # 调用智能体聊天接口
            answer = ai.chat(prompt)

            progress_bar.progress(100)
            time.sleep(0.2)
            progress_bar.empty()
            status_text.empty()
            st.write(answer)
            st.session_state.msgs.append({"role": "assistant", "content": answer})

        # ====================== 新增：手动保存并导出TXT ======================
        try:
            # 构造对话内容
            save_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            dialog_content = f"【提问时间】{save_time}\n【用户问题】\n{prompt}\n\n【智能体回答】\n{answer}\n"
            file_name = f"智能对话_{save_time.replace(' ','_').replace(':','-')}.txt"

            # 提供保存按钮
            st.download_button(
                label="💾 保存此条对话到TXT",
                data=dialog_content,
                file_name=file_name,
                mime="text/plain",
                use_container_width=True
            )
        except Exception as e:
            pass

    # 清空聊天记录按钮（原有功能不变）
    if st.session_state.msgs and st.button("🗑️ 清空聊天记录", use_container_width=True):
        st.session_state.msgs = []
        st.rerun()
# ====================== TAB 4: 历史档案（新增删除单条） ======================
with tabs[3]:
    st.subheader("历史精简记忆")
    archive_list = ai.db.get("archive", [])
    if not archive_list:
        st.info("ℹ️ 暂无历史诊断记录。请在工作台输入数据并执行分析后生成。")
    else:
        st.caption(f"📜 共 {len(archive_list)} 条历史记录")
        for i, item in enumerate(reversed(archive_list)):
            if isinstance(item, dict):
                record_id = item.get('id', '')
                time_str = item.get('time', '未知时间')
                source_str = item.get('source', '未知来源')
                content_str = item.get('content', '无内容')
                expander_title = f"📁 记录 | 🕒 {time_str} | 📑 {source_str}"
                with st.expander(expander_title):
                    st.markdown("**【研判全文】**")
                    st.write(content_str)
                    if st.button(f"🗑️ 删除此条记录", key=f"del_{record_id}", use_container_width=True):
                        if ai.delete_single_record(record_id):
                            st.success("已删除")
                            st.rerun()
                        else:
                            st.error("删除失败")

    # 导出功能（完全保留）
    if st.button("📤 导出历史记录", use_container_width=True):
        try:
            export_data = []
            for item in archive_list:
                if isinstance(item, dict):
                    export_data.append({
                        "序号": archive_list.index(item) + 1,
                        "时间": item.get('time', ''),
                        "数据源": item.get('source', ''),
                        "内容": item.get('content', '')[:500] + "..." if len(item.get('content', '')) > 500 else item.get('content', '')
                    })
            export_df = pd.DataFrame(export_data)
            import io
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                export_df.to_excel(writer, index=False, sheet_name="历史记录")
            excel_data = output.getvalue()
            st.download_button(
                label="下载Excel文件（无乱码）",
                data=excel_data,
                file_name=f"投研分析历史记录_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
            st.success("✅ 数据已准备好，点击按钮下载即可")
        except Exception as e:
            st.error(f"❌ 导出失败：{str(e)}")

# ====================== TAB 5: 管理后台 ======================
with tabs[4]:
    st.subheader("自主学习与运维")
    core_memory = ai.db.get("coreMemory", "无")
    st.markdown("#### 🧠 核心策略记忆")
    st.text_area("核心策略内容", value=core_memory, height=200, disabled=True)

    col_buttons = st.columns(3, gap="small")
    with col_buttons[0]:
        if st.button("🔄 同步本地知识库", use_container_width=True):
            ai.save()
            st.success("✅ 已成功同步本地知识库")
    with col_buttons[1]:
        if st.button("🧹 清空分析数据", use_container_width=True, type="secondary"):
            if st.checkbox("确认清空所有分析数据（不可恢复）"):
                ai.db.clear()
                st.session_state.msgs = []
                st.rerun()
    with col_buttons[2]:
        if st.button("ℹ️ 系统信息", use_container_width=True, type="secondary"):
            st.info(f"""
            📅 最后刷新时间：{st.session_state.last_refresh.strftime('%Y-%m-%d %H:%M:%S')}
            📊 智能体状态：已初始化
            🗂️ 历史记录数：{len(ai.db.get('archive', []))}
            💬 聊天记录数：{len(st.session_state.msgs)}
            """)

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("📊 系统状态监控")
    col1, col2, col3 = st.columns(3)
    col1.metric("分析任务数", len(ai.db.get('archive', [])))
    col2.metric("聊天交互数", len(st.session_state.msgs) // 2)
    col3.metric("完成诊断数", 1 if ai.db.get('diag_results', {}).get('dupont') else 0)
