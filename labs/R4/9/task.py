"""Size and memory of a model from its config.json. AI wrote it from the formula of GPT-2. On real models the answers are wrong
by billions. Run `uv run python R4/9/show.py`, compare with the real sizes, fix `params` and `cache_bytes`. `linear_layer` is right.

text(raw): the part of the config about the text model: raw["text_config"] if there is one, otherwise raw itself.

params(raw): number of weights of the TEXT model, without pictures and other additions. C = hidden_size, H = num_attention_heads,
  K = num_key_value_heads, d = head_dim if the key is there, otherwise C / H, F = intermediate_size, V = vocab_size.
  - table of tokens V·C, the output layer: one more V·C, only when tie_word_embeddings is false;
  - attention: q: C → H·d, k and v: C → K·d, out: H·d → C, no bias. With "attn_output_gate": true the layer q is twice as wide
    (the second half is the gate). Models with model_type "qwen3" and "qwen3_5_text" have two more norms of d numbers;
  - "linear_attention" in layer_types: linear_layer(c) instead of attention;
  - MLP with a gate: THREE matrices C × F;  norms: two of C numbers in a layer and one after the last layer.
  Mixture of experts (num_local_experts > 0) is not supported: ValueError.
cache_bytes(raw, tokens, size=2): bytes of the KV cache of one dialogue: k and v of every token in every layer with usual attention,
  `size` bytes a number. Layers of linear attention do not store tokens.
"""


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


def params(raw: dict) -> int:
    c = text(raw)
    C, H, F, V = c["hidden_size"], c["num_attention_heads"], c["intermediate_size"], c["vocab_size"]
    d = C // H
    attention = 4 * C * H * d
    mlp = 2 * C * F
    total = 2 * V * C
    for _ in range(c["num_hidden_layers"]):
        total += attention + mlp + 2 * C
    return total + C


def cache_bytes(raw: dict, tokens: int, size: int = 2) -> int:
    c = text(raw)
    return 2 * c["num_hidden_layers"] * c["hidden_size"] * tokens * size
