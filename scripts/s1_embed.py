"""Stage 1a: synopsis embeddings, computed once. Reads metadata only (no entries). Refuses to overwrite."""
import hashlib
import json
import sys

import numpy as np
import pandas as pd

import wt_core as w

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
OUT, META = w.ROOT / "data/processed/embeddings.parquet", w.ROOT / "data/processed/embeddings_meta.json"


def texts():
    T = pd.read_parquet(w.ROOT / "data/processed/titles.parquet", columns=["tmdb_id", "release", "genres"])
    T = T[T.release.between("2021-07-01", "2025-12-31") & (T.genres != "")]
    D = pd.read_parquet(w.ROOT / "data/processed/tmdb_details.parquet", columns=["tmdb_id", "overview"])
    T = T.merge(D, on="tmdb_id", how="left", validate="1:1").sort_values("tmdb_id").reset_index(drop=True)
    T["overview"] = T.overview.fillna("").str.strip()
    return T


def main():
    if OUT.exists():
        sys.exit(f"{OUT.name} exists; embeddings are computed once")
    import huggingface_hub
    import sentence_transformers
    import torch
    import transformers
    from sentence_transformers import SentenceTransformer
    T = texts()
    rev = huggingface_hub.HfApi().model_info(MODEL).sha
    m = SentenceTransformer(MODEL, revision=rev, device="cpu")
    E = np.full((len(T), m.get_sentence_embedding_dimension()), np.nan, dtype="float32")
    ok = (T.overview != "").to_numpy()
    E[ok] = m.encode(T.overview[ok].tolist(), batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    again = m.encode(T.overview[ok].tolist()[:100], batch_size=7, normalize_embeddings=True, show_progress_bar=False)
    n_tok = [len(m.tokenizer(t).input_ids) for t in T.overview[ok]]
    df = pd.DataFrame(E, columns=[f"e{i}" for i in range(E.shape[1])])
    df.insert(0, "tmdb_id", T.tmdb_id)
    df.insert(1, "text_sha256", [hashlib.sha256(t.encode()).hexdigest() for t in T.overview])
    df.to_parquet(OUT, index=False)
    info = dict(model=MODEL, revision=rev, dim=int(E.shape[1]), n_titles=len(T), n_empty=int((~ok).sum()), normalized=True, fine_tuned=False,
                max_seq_length=m.max_seq_length, longest_tokens=max(n_tok), n_truncated=int(sum(n > m.max_seq_length for n in n_tok)),
                max_abs_diff_on_rerun_100=float(np.abs(again - E[ok][:100]).max()),
                versions=dict(sentence_transformers=sentence_transformers.__version__, transformers=transformers.__version__, torch=torch.__version__),
                all_text_sha256=hashlib.sha256("\n".join(df.text_sha256).encode()).hexdigest())
    META.write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
