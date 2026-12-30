def text(raw: dict) -> dict:
    return raw.get("text_config", raw)


def linear_layer(c: dict) -> int:
    """Gated DeltaNet, the linear attention of Qwen3.5."""
    C = c["hidden_size"]
    keys = c["linear_num_key_heads"] * c["linear_key_head_dim"]
    values = c["linear_num_value_heads"] * c["linear_value_head_dim"]
    qkv = 2 * keys + values
    heads = c["linear_num_value_heads"]
    #      q, k, v   gate         two rates       short convolution                    A, dt        norm                          out
    return C * qkv + C * values + 2 * C * heads + qkv * c["linear_conv_kernel_dim"] + 2 * heads + c["linear_value_head_dim"] + values * C


def layers(c: dict) -> list[str]:
    return c.get("layer_types") or ["full_attention"] * c["num_hidden_layers"]


def head_dim(c: dict) -> int:
    return c.get("head_dim") or c["hidden_size"] // c["num_attention_heads"]


def params(raw: dict) -> int:
    c = text(raw)
    if c.get("num_local_experts"):
        raise ValueError("mixture of experts is not supported")
    C, H, K, F, V = [c[k] for k in ("hidden_size", "num_attention_heads", "num_key_value_heads", "intermediate_size", "vocab_size")]
    d = head_dim(c)
    q = C * H * d * (2 if c.get("attn_output_gate") else 1)
    attention = q + 2 * C * K * d + H * d * C + (2 * d if c["model_type"] in ("qwen3", "qwen3_5_text") else 0)
    total = V * C * (1 if c["tie_word_embeddings"] else 2) + C
    for kind in layers(c):
        total += (linear_layer(c) if kind == "linear_attention" else attention) + 3 * C * F + 2 * C
    return total


def cache_bytes(raw: dict, tokens: int, size: int = 2) -> int:
    c = text(raw)
    usual = sum(kind != "linear_attention" for kind in layers(c))
    return 2 * usual * c["num_key_value_heads"] * head_dim(c) * tokens * size
