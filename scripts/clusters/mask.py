"""Take out what says which show a passage is from: names, then words that belong to one show or world only."""
import collections, os, re
import numpy as np

NER = dict(id="Xenova/bert-base-NER", revision="8e892123e8b7c2c0c2bd1dcb598b7d244c4e53aa")
NER_LABELS = ["O", "B-MISC", "I-MISC", "B-PER", "I-PER", "B-ORG", "I-ORG", "B-LOC", "I-LOC"]
SWAP = {"PER": "someone", "LOC": "somewhere", "ORG": "a group", "MISC": "something"}
WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
OWN_SHARE, OWN_MIN = 0.7, 4       # a word belongs to one world if it has 70% of its uses there, from 4 uses up


def ner(texts, models):
    """For each text, {word start: PER|LOC|ORG|MISC}."""
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    get = lambda f: hf_hub_download(NER["id"], f, revision=NER["revision"], cache_dir=models)
    t = Tokenizer.from_file(get("tokenizer.json")); t.padding = t.truncation = None; tok = t.compile()
    o = ort.SessionOptions(); o.intra_op_num_threads = 4
    net = ort.InferenceSession(get("onnx/model_quantized.onnx"), o, providers=["CPUExecutionProvider"])
    want = {i.name for i in net.get_inputs()}
    out = []
    for text in texts:
        ids, at = [101], [None]        # word by word, so each label can be put back on its word
        for m in re.finditer(r"\w+|[^\w\s]", text):
            for i in tok.encode(m.group(), add_special_tokens=False).ids: ids.append(i); at.append(m.start())
        ids, at = ids[:511] + [102], at[:511] + [None]
        a = np.array([ids], dtype=np.int64)
        feed = {"input_ids": a, "attention_mask": np.ones_like(a), "token_type_ids": np.zeros_like(a)}
        lab = net.run(None, {k: v for k, v in feed.items() if k in want})[0][0].argmax(-1)
        hit = {}
        for s, l in zip(at, lab):
            if l and s is not None: hit.setdefault(s, NER_LABELS[l][2:])
        out.append(hit)
    return out


def lower_counts(texts):
    return collections.Counter(w for t in texts for w in WORD.findall(t) if w[0].islower())


def mask_names(texts, shows, hits, low=None):
    """Names from the recogniser, plus every word with a capital inside a sentence, plus the same words at a start."""
    starts = [{m.end() for m in re.finditer(r"(?:^|[.!?:][\"”')]*\s+|[\"“(])", t)} for t in texts]
    low = low or lower_counts(texts)     # words also seen in lower case are not names; a new text brings its own list
    names = collections.defaultdict(set)
    for t, s, h, sh in zip(texts, starts, hits, shows):
        for m in WORD.finditer(t):
            w = m.group()
            if w[0].isupper() and w not in ("I", "I'm", "I've", "I'll") and m.start() not in s: names[sh].add(base(w))
            elif w[0].isupper() and any(h.get(i) for i in range(m.start(), m.end())) and not low[w.lower()]: names[sh].add(base(w))
    out = []
    for t, s, h, sh in zip(texts, starts, hits, shows):
        parts, at, last, before = [], 0, None, ""
        for m in WORD.finditer(t):
            w = m.group()
            if not (w[0].isupper() and base(w) in names[sh]) or (m.start() in s and low[base(w).lower()] > 2): last = None if w[0].isupper() or w[0].islower() else last; continue
            kinds = [h[i] for i in range(m.start(), m.end()) if h.get(i)]
            swap = SWAP[kinds[0]] if kinds else "something"
            gap = t[at:m.start()]
            joined = re.fullmatch(r"[\s\"“”&]*", gap) or (re.fullmatch(r"\.\s*", gap) and len(before) <= 3)   # "Dr. X", not "met X. Y left"
            if last == at and joined: parts.append("")          # one swap for a run of names
            else: parts.append(gap + swap)
            if re.search(r"['’]s$", w): parts.append("'s")
            at = last = m.end() + len(re.match(r"\d*", t[m.end():]).group()); before = w
        parts.append(t[at:])
        t = re.sub(r"\s+", " ", "".join(parts))
        out.append(re.sub(r"\b(the|a|an|his|her|their) a group", r"\1 group", t, flags=re.I))
    return out


def base(w): return re.sub(r"['’]s$", "", w)


def stem(w):
    w = w.lower().replace("’", "'")
    w = re.sub(r"'s$", "", w)
    for end in ("ies", "ing", "ed", "es", "s"):
        if w.endswith(end) and len(w) - len(end) >= 4: return w[:-len(end)] + ("y" if end == "ies" else "")
    return w


def own_words(texts, worlds):
    """{stem: world} for words that sit almost entirely in one show or shared world."""
    by = collections.defaultdict(collections.Counter)
    for t, w in zip(texts, worlds):
        for x in WORD.findall(t): by[stem(x)][w] += 1
    size = collections.Counter(worlds); n = len(worlds)
    out = {}
    for s, c in by.items():
        w, k = c.most_common(1)[0]; tot = sum(c.values())
        if tot >= OWN_MIN and k / tot >= OWN_SHARE and k / tot > 3 * size[w] / n: out[s] = w
    return out


def mask_words(texts, own):
    return [WORD.sub(lambda m: "something" if stem(m.group()) in own else m.group(), t) for t in texts]
