import io
from pathlib import Path

import pdfplumber
import config_data as config

from multimodal_parser import ImageCaptionGenerator, extract_formula_lines, table_to_markdown
from .base_loader import DocumentChunk


class PdfDocumentLoader:
    """PDF 多模态解析器：抽取文本、表格、公式和图片语义。"""

    def __init__(self, asset_dir: str):
        self.asset_dir = Path(asset_dir)
        self.image_caption_generator = ImageCaptionGenerator()

    def load(self, file_bytes: bytes, filename: str, file_id: str) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        pdf_asset_dir = self.asset_dir / Path(filename).stem / file_id[:8]
        pdf_asset_dir.mkdir(parents=True, exist_ok=True)

        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page_index, page in enumerate(pdf.pages, start=1):
                asset_path = self._save_page_snapshot(page, pdf_asset_dir, page_index)
                text = page.extract_text() or ""

                if text.strip():
                    chunks.append(
                        DocumentChunk(
                            content=f"[PDF文本]\n{text.strip()}",
                            metadata=self._metadata(filename, "text", page_index, asset_path),
                        )
                    )

                for table_index, table in enumerate(page.extract_tables() or [], start=1):
                    markdown_table = table_to_markdown(table)
                    if not markdown_table:
                        continue
                    chunks.append(
                        DocumentChunk(
                            content=(
                                "[PDF表格]\n"
                                f"第 {page_index} 页第 {table_index} 个表格：\n"
                                f"{markdown_table}"
                            ),
                            metadata=self._metadata(
                                filename, "table", page_index, asset_path, table_index
                            ),
                        )
                    )

                for formula_index, formula in enumerate(extract_formula_lines(text), start=1):
                    chunks.append(
                        DocumentChunk(
                            content=(
                                "[PDF公式]\n"
                                f"第 {page_index} 页公式：{formula}\n"
                                "可结合该页上下文解释公式变量和适用场景。"
                            ),
                            metadata=self._metadata(
                                filename, "formula", page_index, asset_path, formula_index
                            ),
                        )
                    )

                if asset_path:
                    image_caption = self._generate_page_image_caption(asset_path, page_index)
                    if image_caption:
                        chunks.append(
                            DocumentChunk(
                                content=(
                                    "[PDF页面图片语义]\n"
                                    f"第 {page_index} 页页面截图的视觉描述：\n"
                                    f"{image_caption}"
                                ),
                                metadata=self._metadata(
                                    filename, "image_caption", page_index, asset_path
                                ),
                            )
                        )

                    chunks.append(
                        DocumentChunk(
                            content=(
                                "[PDF页面视觉快照]\n"
                                f"第 {page_index} 页包含页面排版、示意图、表格或图形元素，"
                                "可用于回答时回溯原始视觉来源。"
                            ),
                            metadata=self._metadata(filename, "page_image", page_index, asset_path),
                        )
                    )

                for image_index, image_path in enumerate(
                    self._save_embedded_images(page, pdf_asset_dir, page_index), start=1
                ):
                    image_caption = self.image_caption_generator.generate(image_path)
                    chunks.append(
                        DocumentChunk(
                            content=(
                                "[PDF嵌入图片语义]\n"
                                f"第 {page_index} 页第 {image_index} 张图片描述：\n"
                                f"{image_caption}"
                            ),
                            metadata=self._metadata(
                                filename, "image_caption", page_index, image_path, image_index
                            ),
                        )
                    )

        return chunks

    def _metadata(
        self,
        filename: str,
        content_type: str,
        page: int,
        asset_path: str,
        item_index: int | str = "",
    ) -> dict:
        return {
            "source": filename,
            "content_type": content_type,
            "page": page,
            "item_index": item_index,
            "asset_path": asset_path,
        }

    def _save_page_snapshot(self, page, output_dir: Path, page_index: int) -> str:
        output_path = output_dir / f"page_{page_index:03d}.png"
        try:
            image = page.to_image(resolution=120)
            image.save(str(output_path), format="PNG")
        except Exception:
            return ""
        return str(output_path)

    def _generate_page_image_caption(self, asset_path: str, page_index: int) -> str:
        if page_index > config.max_image_caption_pages:
            return ""
        return self.image_caption_generator.generate(asset_path)

    def _save_embedded_images(self, page, output_dir: Path, page_index: int) -> list[str]:
        image_paths = []
        for image_index, image_meta in enumerate(page.images or [], start=1):
            output_path = output_dir / f"page_{page_index:03d}_image_{image_index:02d}.png"
            try:
                bbox = (
                    image_meta["x0"],
                    image_meta["top"],
                    image_meta["x1"],
                    image_meta["bottom"],
                )
                cropped = page.crop(bbox).to_image(resolution=160)
                cropped.save(str(output_path), format="PNG")
                image_paths.append(str(output_path))
            except Exception:
                continue
        return image_paths
