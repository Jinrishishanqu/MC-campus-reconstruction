"""Serve one trusted, in-memory chat-completions request in a fresh CUDA process."""
import base64
import io
import json
from pathlib import Path
import os
import sys

TRI = Path(__file__).resolve().parents[1] / "local/tri"
MODEL = TRI / "qwen3-vl-4b"
sys.path.insert(0, str(TRI / "vlm-packages"))


def complete(request):
    import torch
    from PIL import Image
    from transformers import Qwen3VLForConditionalGeneration, AutoProcessor
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this local VLM")
    torch.set_num_threads(4)
    torch.cuda.set_per_process_memory_fraction(.78)
    torch.cuda.reset_peak_memory_stats()
    processor = AutoProcessor.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False)
    messages, images = [], []
    for item in request["messages"]:
        content = []
        for part in item["content"]:
            if part["type"] == "text":
                content.append(part)
            else:
                url = part["image_url"]["url"]
                if not url.startswith("data:image/jpeg;base64,"):
                    raise ValueError("only inline JPEGs")
                buf = io.BytesIO(base64.b64decode(url.split(",", 1)[1], validate=True))
                with Image.open(buf) as raw:
                    images.append(raw.convert("RGB"))
                content.append({"type": "image"})
        messages.append(dict(role=item["role"], content=content))
    prompt = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = processor(text=[prompt], images=images or None, padding=True, return_tensors="pt").to("cuda")
    count = inputs.input_ids.shape[1]
    if count > 16000:
        raise ValueError("local input exceeds 16000 tokens")
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        MODEL, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        dtype=torch.bfloat16, attn_implementation="sdpa").eval().to("cuda")
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=request["max_tokens"], do_sample=False)
    tokens = output[0, count:]
    content = processor.decode(tokens, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    return {"choices": [{"message": {"role": "assistant", "content": content},
                         "finish_reason": "stop" if len(tokens) < request["max_tokens"] else "length"}],
            "usage": {"prompt_tokens": count, "completion_tokens": len(tokens),
                      "peak_allocated_mib": round(torch.cuda.max_memory_allocated()/2**20, 1),
                      "pid": os.getpid()}}


if __name__ == "__main__":
    result = complete(json.loads(sys.stdin.buffer.read()))
    print(json.dumps(result, ensure_ascii=True, allow_nan=False))
