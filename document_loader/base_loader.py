from dataclasses import dataclass, field


@dataclass
class DocumentChunk:
    """统一承载不同模态解析后的可检索文本。"""

    content: str
    metadata: dict = field(default_factory=dict)
