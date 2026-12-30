"""Passage vectors, cached by text, so a rerun only embeds what changed."""
import hashlib, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# The first two are the pair from round one: one finds the clusters, the other checks them. The last two are larger
# and only bear witness; they were tried as the main pair and agreed with each other no better.
MODELS = {
    "minilm": dict(id="sentence-transformers/all-MiniLM-L6-v2", revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41", pool="mean"),
    "bge-small": dict(id="BAAI/bge-small-en-v1.5", revision="5c38ec7c405ec4b44b94cc5a9bb96e735b38267a", pool="cls"),
    "mpnet": dict(id="sentence-transformers/all-mpnet-base-v2", revision="e8c3b32edf5434bc2275fc9bab85f82640a19130", pool="mean"),
    "bge-base": dict(id="BAAI/bge-base-en-v1.5", revision="a5beb1e3e68b9ab74eb54cfd186867f64f240e1a", pool="cls"),
}
BATCH, LONGEST = 16, 384


def embed(name, texts, models, threads=2):
    spec = MODELS[name]
    path = os.path.join(HERE, ".cache", name + ".npz")
    keys = [hashlib.sha1((str(spec["revision"]) + t).encode()).hexdigest() for t in texts]
    store = {}
    if os.path.exists(path):
        z = np.load(path); store = dict(zip(z["keys"].tolist(), z["vecs"]))
    todo = sorted({k: t for k, t in zip(keys, texts) if k not in store}.items(), key=lambda kt: len(kt[1]))
    if todo:
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer
        get = lambda f: hf_hub_download(spec["id"], f, revision=spec["revision"], cache_dir=models)
        t = Tokenizer.from_file(get("tokenizer.json")); t.padding = t.truncation = None; tok = t.compile()
        pad = 1 if name == "mpnet" else 0
        o = ort.SessionOptions(); o.intra_op_num_threads = threads
        net = ort.InferenceSession(get("onnx/model.onnx"), o, providers=["CPUExecutionProvider"])
        want = {i.name for i in net.get_inputs()}
        for i in range(0, len(todo), BATCH):          # similar lengths together, so little is wasted on padding
            ids = [tok.encode(t).ids for _, t in todo[i:i + BATCH]]
            ids = [x if len(x) <= LONGEST else x[:LONGEST - 1] + x[-1:] for x in ids]        # the rest of a very long text is not read
            n = max(map(len, ids))
            a = np.array([x + [pad] * (n - len(x)) for x in ids], dtype=np.int64)
            m = np.array([[1] * len(x) + [0] * (n - len(x)) for x in ids], dtype=np.int64)
            feed = {"input_ids": a, "attention_mask": m, "token_type_ids": np.zeros_like(a)}
            h = net.run(None, {k: v for k, v in feed.items() if k in want})[0]
            v = (h * m[..., None]).sum(1) / m.sum(1, keepdims=True) if spec["pool"] == "mean" else h[:, 0]
            for (k, _), x in zip(todo[i:i + BATCH], v / np.linalg.norm(v, axis=1, keepdims=True)): store[k] = x.astype(np.float32)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez(path, keys=np.array(list(store)), vecs=np.stack(list(store.values())))
    return np.stack([store[k] for k in keys])
