# 多模态 RAG 智能客服项目

本项目在原有 TXT 文本文档 RAG 的基础上，新增了多模态 PDF 知识库构建能力。系统可以解析 PDF 中的非结构化文本、表格、公式片段，并为每一页保存页面视觉快照，最终统一写入 Chroma 向量库供智能客服检索问答。

## 当前能力

- 支持上传 `.txt` 和 `.pdf` 文件。
- PDF 解析内容包括：
  - 页面文本；
  - 表格，并自动转换为 Markdown 表格；
  - 疑似公式行；
  - 页面截图和嵌入图片；
  - 调用视觉模型生成图片语义描述，并作为 `image_caption` 写入向量库；
  - 页面视觉快照路径，用于追溯图片、版式、图形等视觉信息。
- 向量库元数据包含来源文件、页码、内容类型、页面快照路径。
- 问答时会要求模型在回答末尾列出依据来源。

## 项目结构

```text
RAG项目/
├── app.py                       # 多模态知识库与智能客服统一页面
├── knowledge_base.py             # 知识库写入服务
├── rag.py                        # RAG 检索问答链
├── vector_stores.py              # Chroma 向量库封装
├── config_data.py                # 配置项
├── chat_session_store.py          # 多会话管理
├── file_history_store.py          # 对话历史文件存储
├── document_loader/              # 文档解析模块
│   ├── base_loader.py
│   ├── text_loader.py
│   └── pdf_loader.py
├── multimodal_parser/            # 多模态内容解析工具
│   ├── table_parser.py
│   └── formula_parser.py
├── data/
│   ├── pending_uploads/          # TXT/PDF 文件目录
│   └── assets/                   # PDF 页面快照
├── chat_history/                 # 不同会话的对话历史
└── chroma_db/                    # Chroma 本地向量库
```

## 启动方式

安装依赖：

```bash
pip install -r requirements.txt
```

配置通义千问/DashScope API Key：

```bash
# Windows PowerShell
$env:DASHSCOPE_API_KEY="你的DashScope API Key"
```

启动统一页面：

```bash
python -m streamlit run app.py --server.port 8501
```

访问地址：

- 多模态 RAG 智能客服：http://127.0.0.1:8501

## 使用流程

1. 打开统一页面。
2. 在侧边栏选择已有会话，或输入名称创建新会话。
3. 在侧边栏上传 TXT/PDF 文件，文件会统一保存到 `data/pending_uploads/` 目录。
4. 点击“导入知识库”将目录中的文件解析入库。
5. 在主页面提问。
6. 回答末尾会显示使用到的来源文件、页码和资料类型。

## 多会话历史

每个会话会在 `chat_history/` 目录下生成一个独立文件，例如：

```text
chat_history/user_001
chat_history/test_session
```

页面侧边栏支持选择会话、创建新会话和清空当前会话。不同会话的历史互不影响。

## 已验证示例

已将 `clothing_size_care_color_guide.pdf` 按图片语义增强版本写入知识库，解析结果如下：

```text
formula 2 段，image_caption 14 段，page_image 6 段，table 4 段，text 6 段
```

测试问题：

```text
针织衣服应该怎么洗和晾晒？
```

系统能够命中 PDF 第 4 页的洗涤养护文本和面料表格，并基于资料回答。

图片语义测试问题：

```text
PDF封面上展示了哪些衣服图示？
```

系统能够命中 PDF 第 1 页的 `image_caption`，回答封面中的白T恤、针织上衣和牛仔裤图示。

## 后续可继续增强的方向

- 接入 OCR，对扫描版 PDF 或图片中的细小文字进行更稳定识别。
- 增加引用展示组件，在页面中显示来源页码和页面快照。
- 对表格建立专门的结构化检索能力，提高尺码表、参数表类问题的准确率。
