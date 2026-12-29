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


def attention_backend():
    """Avoid the quadratic GQA math fallback on CUDA builds without Flash Attention."""
    import torch
    if torch.backends.cuda.is_flash_attention_available():
        return "sdpa"
    from transformers import AttentionInterface
    from transformers.masking_utils import AttentionMaskInterface, sdpa_mask
    from transformers.integrations.sdpa_attention import repeat_kv, sdpa_attention_forward

    def prefill(module, query, key, value, attention_mask=None, dropout=0., scaling=None,
                is_causal=None, **kwargs):
        groups = getattr(module, "num_key_value_groups", 1)
        if groups > 1 and query.size(2) > 1 and attention_mask is None:
            # Duplicate KV only for the current prefill layer, never the decode cache.
            out = torch.nn.functional.scaled_dot_product_attention(
                query, repeat_kv(key, groups), repeat_kv(value, groups), dropout_p=dropout,
                is_causal=module.is_causal if is_causal is None else is_causal, scale=scaling)
            return out.transpose(1, 2).contiguous(), None
        return sdpa_attention_forward(module, query, key, value, attention_mask, dropout=dropout,
                                      scaling=scaling, is_causal=is_causal, **kwargs)

    name = "campus_sdpa"
    AttentionInterface.register(name, prefill)
    AttentionMaskInterface.register(name, sdpa_mask)
    return name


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
    attention = attention_backend()
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        MODEL, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        dtype=torch.bfloat16, attn_implementation=attention).eval().to("cuda")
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
