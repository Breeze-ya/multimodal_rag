from pathlib import Path

import config_data as config


class ImageCaptionGenerator:
    """调用视觉模型，将图片转换成可检索的中文语义描述。"""

    def __init__(self):
        self.enabled = config.enable_image_caption
        self.model_name = config.vision_model_name
        self.prompt = config.image_caption_prompt

    def generate(self, image_path: str) -> str:
        if not self.enabled:
            return ""

        try:
            from dashscope import MultiModalConversation

            image_uri = "file://" + str(Path(image_path).resolve()).replace("\\", "/")
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"image": image_uri},
                        {"text": self.prompt},
                    ],
                }
            ]
            response = MultiModalConversation.call(
                model=self.model_name,
                messages=messages,
            )
            return self._parse_response(response)
        except Exception as exc:
            return f"图片语义描述生成失败：{type(exc).__name__}: {exc}"

    def _parse_response(self, response) -> str:
        if getattr(response, "status_code", None) != 200:
            code = getattr(response, "code", "")
            message = getattr(response, "message", "")
            return f"图片语义描述生成失败：{code} {message}".strip()

        output = getattr(response, "output", None)
        choices = getattr(output, "choices", None) if output is not None else None
        if not choices:
            return ""

        content = choices[0].message.content
        if isinstance(content, str):
            return content.strip()

        text_parts = []
        for item in content:
            if isinstance(item, dict) and item.get("text"):
                text_parts.append(item["text"])

        return "\n".join(text_parts).strip()
