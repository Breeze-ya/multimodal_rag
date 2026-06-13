from pathlib import Path

import streamlit as st

import chat_session_store
import config_data as config
from knowledge_base import KnowledgeBaseService
from rag import RagService


def init_state():
    if "current_session_id" not in st.session_state:
        st.session_state["current_session_id"] = config.default_session_id

    if "kb_service" not in st.session_state:
        st.session_state["kb_service"] = KnowledgeBaseService()

    if "rag" not in st.session_state:
        st.session_state["rag"] = RagService()


def get_pending_files():
    pending_dir = Path(config.pending_upload_directory)
    pending_dir.mkdir(parents=True, exist_ok=True)
    pending_files = [
        path
        for path in sorted(pending_dir.iterdir())
        if path.is_file() and path.suffix.lower().lstrip(".") in config.supported_file_types
    ]
    return pending_dir, pending_files


def render_knowledge_base_panel():
    st.sidebar.header("知识库")

    pending_dir, pending_files = get_pending_files()
    st.sidebar.caption(f"文件目录：{pending_dir}")

    uploaded_files = st.sidebar.file_uploader(
        "上传文件",
        type=config.supported_file_types,
        accept_multiple_files=True,
    )

    if uploaded_files:
        for uploaded_file in uploaded_files:
            output_path = pending_dir / uploaded_file.name
            output_path.write_bytes(uploaded_file.getvalue())
            st.sidebar.write(f"已保存：{uploaded_file.name}")
        _, pending_files = get_pending_files()

    if pending_files:
        st.sidebar.write("文件列表：")
        for path in pending_files:
            st.sidebar.write(f"- {path.name}")

        if st.sidebar.button("导入知识库", use_container_width=True):
            with st.sidebar.status("正在导入知识库...", expanded=True) as status:
                for path in pending_files:
                    result = st.session_state["kb_service"].upload_by_file(
                        path.read_bytes(), path.name
                    )
                    st.write(f"{path.name}：{result}")
                status.update(label="导入完成", state="complete")
    else:
        st.sidebar.write("暂无可导入文件。")


def render_session_panel():
    st.sidebar.header("对话会话")

    sessions = chat_session_store.list_sessions()
    current_session_id = st.session_state["current_session_id"]
    if current_session_id not in sessions:
        current_session_id = sessions[0]
        st.session_state["current_session_id"] = current_session_id

    selected_session_id = st.sidebar.selectbox(
        "当前会话",
        options=sessions,
        index=sessions.index(current_session_id),
    )
    st.session_state["current_session_id"] = selected_session_id

    new_session_id = st.sidebar.text_input("新会话名称")
    if st.sidebar.button("创建新会话", use_container_width=True):
        created_session_id = chat_session_store.create_session(new_session_id)
        st.session_state["current_session_id"] = created_session_id
        st.rerun()

    if st.sidebar.button("清空当前会话", use_container_width=True):
        chat_session_store.clear_session(st.session_state["current_session_id"])
        st.rerun()


def stream_response(prompt):
    ai_res_list = []
    session_config = chat_session_store.build_session_config(st.session_state["current_session_id"])
    res_stream = st.session_state["rag"].chain.stream({"input": prompt}, session_config)

    def capture(generator):
        for chunk in generator:
            text = str(chunk)
            ai_res_list.append(text)
            yield text

    try:
        st.chat_message("assistant").write_stream(capture(res_stream))
    except Exception as exc:
        error_message = f"回答生成失败：{type(exc).__name__}: {exc}"
        st.chat_message("assistant").error(error_message)


def render_chat_panel():
    st.title("多模态 RAG 智能客服")
    st.caption(f"当前会话：{st.session_state['current_session_id']}")
    st.divider()

    history_messages = chat_session_store.get_session_messages(st.session_state["current_session_id"])
    if not history_messages:
        st.chat_message("assistant").write("你好，有什么可以帮助你？")
    else:
        for message in history_messages:
            role = "user" if message.type == "human" else "assistant"
            st.chat_message(role).write(message.content)

    prompt = st.chat_input("请输入问题")

    if prompt:
        st.chat_message("user").write(prompt)

        with st.spinner("AI思考中..."):
            stream_response(prompt)


st.set_page_config(page_title="多模态 RAG 智能客服", layout="wide")
init_state()
render_session_panel()
render_knowledge_base_panel()
render_chat_panel()
