import threading
import time


MODEL_ID = "erax-ai/EraX-Translator-V1.0"
MODEL_REVISION = "f28cb898746c9396a11497f8008312309ae7dc85"

MAX_INPUT_TOKENS = 1024
MAX_NEW_TOKENS = 128

SYSTEM_PROMPT = """
Bạn là trợ lý chuyên dịch Hán văn cổ sang tiếng Việt.
Hãy dịch sát nghĩa, giữ đúng nội dung nguyên bản.
Không bổ sung thông tin hoặc lời bình.
Chỉ trả về bản dịch tiếng Việt.
""".strip()


class EraXBackend:

    def __init__(self):

        import torch
        import transformers

        from transformers import (
            AutoTokenizer,
            Gemma3ForConditionalGeneration
        )

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA unavailable")

        self.torch = torch
        self.transformers = transformers
        self.device = "cuda:0"
        self.lock = threading.Lock()

        start = time.perf_counter()

        self.tokenizer = AutoTokenizer.from_pretrained(
            MODEL_ID,
            revision=MODEL_REVISION
        )

        self.model = (
            Gemma3ForConditionalGeneration.from_pretrained(
                MODEL_ID,
                revision=MODEL_REVISION,
                dtype=torch.bfloat16,
                attn_implementation="eager",
                device_map={"": 0}
            )
        )

        self.model.eval()

        if any(
            not p.is_cuda
            for p in self.model.parameters()
        ):
            raise RuntimeError("Model is not fully on GPU")

        torch.cuda.synchronize()

        self.load_seconds = (
            time.perf_counter() - start
        )

        # Warm-up
        self.translate("飲水思源")


    def translate(self, text):

        text = text.strip()

        if not text:
            raise ValueError("Empty source text")

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": text + "\nDịch sang tiếng Việt."
            }
        ]

        with self.lock:

            prompt = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )

            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                add_special_tokens=False
            ).to(self.device)

            input_tokens = inputs["input_ids"].shape[1]

            if input_tokens > MAX_INPUT_TOKENS:
                raise ValueError("Input exceeds token limit")

            self.torch.cuda.synchronize()
            start = time.perf_counter()

            with self.torch.inference_mode():

                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=MAX_NEW_TOKENS,
                    do_sample=False
                )

            self.torch.cuda.synchronize()

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            new_tokens = outputs[0, input_tokens:]

            translation = self.tokenizer.decode(
                new_tokens,
                skip_special_tokens=True
            ).strip()

        if not translation:
            raise RuntimeError("Empty translation")

        eos_ids = self.model.generation_config.eos_token_id

        if isinstance(eos_ids, int):
            eos_ids = [eos_ids]

        truncated = (
            len(new_tokens) >= MAX_NEW_TOKENS
            and int(new_tokens[-1]) not in (eos_ids or [])
        )

        return {
            "source": text,
            "translation": translation,
            "model": MODEL_ID,
            "latency_ms": round(elapsed_ms, 2),
            "input_tokens": input_tokens,
            "output_tokens": len(new_tokens),
            "truncated": truncated
        }


    def info(self):

        return {
            "model": MODEL_ID,
            "revision": MODEL_REVISION,
            "device": self.device,
            "gpu": self.torch.cuda.get_device_name(0),
            "dtype": str(self.model.dtype),
            "attention": "eager",
            "torch_version": self.torch.__version__,
            "transformers_version": (
                self.transformers.__version__
            ),
            "load_seconds": self.load_seconds,
            "max_input_tokens": MAX_INPUT_TOKENS,
            "max_new_tokens": MAX_NEW_TOKENS
        }