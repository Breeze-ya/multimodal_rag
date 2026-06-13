
md5_path = "./md5.text"
pending_upload_directory = "./data/pending_uploads"
asset_directory = "./data/assets"
chat_history_directory = "./chat_history"
default_session_id = "user_001"
supported_file_types = ["txt", "pdf"]
knowledge_parser_version = "multimodal_v2_image_caption"
enable_image_caption = True
generation_model_name = "qwen3-max"
vision_model_name = "qwen-vl-plus"
max_image_caption_pages = 20
image_caption_prompt = (
    "请用中文详细描述这张PDF页面或图片中的视觉信息，重点提取："
    "商品/图示内容、表格或图形含义、公式、颜色、洗涤符号、尺码信息、"
    "页面中的关键文字，以及这些内容可用于回答用户什么问题。"
)


# Chroma
collection_name = "rag"
persist_directory = "./chroma_db"


# spliter
chunk_size = 1000
chunk_overlap = 100
separators = ["\n\n", "\n", ".", "!", "?", "。", "！", "？", " ", ""]
max_split_char_number = 1000        # 文本分割的阈值

#
similarity_threshold = 4            # 检索返回匹配的文档数量

embedding_model_name = "text-embedding-v4"
chat_model_name = generation_model_name

session_config = {
        "configurable": {
            "session_id": default_session_id,
        }
    }
