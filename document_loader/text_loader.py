from .base_loader import DocumentChunk


class TextDocumentLoader:
    """TXT 文档解析器。"""

    def load(self, data: str, filename: str) -> list[DocumentChunk]:
        return [
            DocumentChunk(
                content=data,
                metadata={
                    "source": filename,
                    "content_type": "text",
                    "page": "",
                },
            )
        ]
