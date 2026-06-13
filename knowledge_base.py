"""
知识库
"""
import os
import config_data as config
import hashlib
from pathlib import Path
from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from datetime import datetime
from document_loader import DocumentChunk, PdfDocumentLoader, TextDocumentLoader


def check_md5(md5_str: str):
    """检查传入的md5字符串是否已经被处理过了
        return False(md5未处理过)  True(已经处理过，已有记录）
    """
    if not os.path.exists(config.md5_path):
        # if进入表示文件不存在，那肯定没有处理过这个md5了
        open(config.md5_path, 'w', encoding='utf-8').close()
        return False
    else:
        for line in open(config.md5_path, 'r', encoding='utf-8').readlines():
            line = line.strip()     # 处理字符串前后的空格和回车
            if line == md5_str:
                return True         # 已处理过

        return False


def save_md5(md5_str: str):
    """将传入的md5字符串，记录到文件内保存"""
    with open(config.md5_path, 'a', encoding="utf-8") as f:
        f.write(md5_str + '\n')


def get_string_md5(input_str: str, encoding='utf-8'):
    """将传入的字符串转换为md5字符串"""

    # 将字符串转换为bytes字节数组
    str_bytes = input_str.encode(encoding=encoding)

    # 创建md5对象
    md5_obj = hashlib.md5()     # 得到md5对象
    md5_obj.update(str_bytes)   # 更新内容（传入即将要转换的字节数组）
    md5_hex = md5_obj.hexdigest()       # 得到md5的十六进制字符串

    return md5_hex


def get_bytes_md5(input_bytes: bytes):
    """将传入的字节数组转换为md5字符串"""
    md5_obj = hashlib.md5()
    md5_obj.update(input_bytes)
    return md5_obj.hexdigest()


class KnowledgeBaseService(object):
    def __init__(self):
        # 如果文件夹不存在则创建，如果存在则跳过
        os.makedirs(config.persist_directory, exist_ok=True)
        os.makedirs(config.asset_directory, exist_ok=True)

        self.chroma = Chroma(
            collection_name=config.collection_name,     # 数据库的表名
            embedding_function=DashScopeEmbeddings(model="text-embedding-v4"),
            persist_directory=config.persist_directory,     # 数据库本地存储文件夹
        )     # 向量存储的实例 Chroma向量库对象

        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,       # 分割后的文本段最大长度
            chunk_overlap=config.chunk_overlap,     # 连续文本段之间的字符重叠数量
            separators=config.separators,       # 自然段落划分的符号
            length_function=len,                # 使用Python自带的len函数做长度统计的依据
        )     # 文本分割器的对象

        self.text_loader = TextDocumentLoader()
        self.pdf_loader = PdfDocumentLoader(config.asset_directory)

    def upload_by_str(self, data: str, filename):
        """将传入的字符串，进行向量化，存入向量数据库中"""
        # 先得到传入字符串的md5值
        md5_hex = get_string_md5(data)

        if check_md5(md5_hex):
            return "[跳过]内容已经存在知识库中"

        chunks = self.text_loader.load(data, filename)
        stats = self._add_chunks(chunks)
        save_md5(md5_hex)

        return f"[成功]内容已经成功载入向量库：{stats}"

    def upload_by_file(self, file_bytes: bytes, filename: str):
        """根据文件类型解析并写入向量库。当前支持 TXT 和 PDF。"""
        suffix = Path(filename).suffix.lower()
        file_md5 = get_bytes_md5(file_bytes)
        processing_id = f"{file_md5}:{config.knowledge_parser_version}"

        if check_md5(processing_id):
            return "[跳过]内容已经存在知识库中"

        self._delete_existing_source(filename)

        if suffix == ".txt":
            text = file_bytes.decode("utf-8")
            chunks = self.text_loader.load(text, filename)
        elif suffix == ".pdf":
            chunks = self.pdf_loader.load(file_bytes, filename, file_md5)
        else:
            return f"[失败]暂不支持的文件类型：{suffix}"

        if not chunks:
            return "[失败]未从文件中解析出可入库内容"

        stats = self._add_chunks(chunks)
        save_md5(processing_id)

        return f"[成功]多模态文档已载入向量库：{stats}"

    def _delete_existing_source(self, filename: str):
        try:
            self.chroma.delete(where={"source": filename})
        except Exception:
            pass

    def _add_chunks(self, chunks: list[DocumentChunk]):
        texts = []
        metadatas = []
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for chunk_index, chunk in enumerate(chunks, start=1):
            parts = self._split_content(chunk.content)
            for part_index, part in enumerate(parts, start=1):
                metadata = dict(chunk.metadata)
                metadata.update(
                    {
                        "create_time": now,
                        "operator": "Breeze",
                        "chunk_index": chunk_index,
                        "part_index": part_index,
                    }
                )
                texts.append(part)
                metadatas.append(metadata)

        if texts:
            self.chroma.add_texts(texts, metadatas=metadatas)

        return self._format_stats(metadatas)

    def _split_content(self, content: str):
        if len(content) > config.max_split_char_number:
            return self.spliter.split_text(content)
        return [content]

    def _format_stats(self, metadatas: list[dict]):
        type_counts = {}
        for metadata in metadatas:
            content_type = metadata.get("content_type", "unknown")
            type_counts[content_type] = type_counts.get(content_type, 0) + 1

        return "，".join(f"{key} {value} 段" for key, value in sorted(type_counts.items()))


if __name__ == '__main__':
    service = KnowledgeBaseService()
    r = service.upload_by_str("周杰轮222", "testfile")
    print(r)
