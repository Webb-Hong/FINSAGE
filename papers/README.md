# FinSage — Research Papers

Core reference papers for the FinSage GenAI stock analysis platform, covering RAG, quantization fine-tuning, BM25 retrieval, rank fusion, embeddings/re-ranking, and the base LLM.

---

## 1. RAG — Retrieval-Augmented Generation

**Full citation:**
Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020).
*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.*
Advances in Neural Information Processing Systems (NeurIPS), 33, 9459–9474.

- **File:** `RAG_Lewis_2020_Retrieval-Augmented_Generation.pdf`
- **ArXiv:** https://arxiv.org/abs/2005.11401
- **PDF:** https://arxiv.org/pdf/2005.11401
- **Relevance:** Core architecture for `src/rag/` — the retriever + generator pipeline pattern used in `src/llm/analyzer.py`.

---

## 2. QLoRA — Efficient Fine-tuning of Quantized LLMs

**Full citation:**
Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023).
*QLoRA: Efficient Finetuning of Quantized LLMs.*
Advances in Neural Information Processing Systems (NeurIPS), 36.

- **File:** `QLoRA_Dettmers_2023_Efficient_Finetuning_Quantized_LLMs.pdf`
- **ArXiv:** https://arxiv.org/abs/2305.14314
- **PDF:** https://arxiv.org/pdf/2305.14314
- **NeurIPS PDF:** https://proceedings.neurips.cc/paper_files/paper/2023/file/1feb87871436031bdc0f2beaa62a049b-Paper-Conference.pdf
- **Relevance:** Basis for the 4-bit NF4 quantization + LoRA (r=16, alpha=32) fine-tuning strategy in `src/llm/model_manager.py` and the planned `src/finetune/` pipeline.

---

## 3. BM25 — The Probabilistic Relevance Framework

**Full citation:**
Robertson, S., & Zaragoza, H. (2009).
*The Probabilistic Relevance Framework: BM25 and Beyond.*
Foundations and Trends® in Information Retrieval, 3(4), 333–389.
Now Publishers Inc.

- **File:** `BM25_Robertson_2009_Probabilistic_Relevance_Framework.pdf`
- **DOI:** https://doi.org/10.1561/1500000019
- **Direct PDF:** https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf
- **Semantic Scholar:** https://www.semanticscholar.org/paper/The-Probabilistic-Relevance-Framework:-BM25-and-Robertson-Zaragoza/47ced790a563344efae66588b5fb7fe6cca29ed3
- **Relevance:** Theoretical foundation for the BM25 keyword scoring used in `src/rag/hybrid_retriever.py` (rank-bm25 library).

---

## 4. RRF — Reciprocal Rank Fusion

**Full citation:**
Cormack, G. V., Clarke, C. L. A., & Buettcher, S. (2009).
*Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods.*
Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR '09), 758–759. ACM.

- **File:** `RRF_Cormack_2009_Reciprocal_Rank_Fusion.pdf`
- **ACM DL:** https://dl.acm.org/doi/10.1145/1571941.1572114
- **Author PDF:** https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf
- **Relevance:** Direct basis for the RRF score fusion formula in `src/rag/hybrid_retriever.py` — combines BM25 and dense vector rankings.

---

## 5. BGE — BAAI General Embedding (C-Pack)

**Full citation:**
Xiao, S., Liu, Z., Zhang, P., & Muennighoff, N. (2023).
*C-Pack: Packaged Resources To Advance General Chinese Embedding.*
arXiv preprint arXiv:2309.07597. Beijing Academy of Artificial Intelligence (BAAI).

- **File:** `BGE_BAAI_2023_C-Pack_General_Chinese_Embeddings.pdf`
- **ArXiv:** https://arxiv.org/abs/2309.07597
- **PDF:** https://arxiv.org/pdf/2309.07597
- **HuggingFace:** https://huggingface.co/BAAI/bge-large-en
- **Relevance:** Describes the BGE model family, including `BAAI/bge-reranker-base` used as the CrossEncoder re-ranker in `src/rag/hybrid_retriever.py`.

---

## 6. Qwen2.5 Technical Report

**Full citation:**
Qwen Team, Alibaba Group. (2024).
*Qwen2.5 Technical Report.*
arXiv preprint arXiv:2412.15115.

- **File:** `Qwen2.5_Technical_Report_2024.pdf`
- **ArXiv:** https://arxiv.org/abs/2412.15115
- **PDF:** https://arxiv.org/pdf/2412.15115
- **HuggingFace:** https://huggingface.co/Qwen
- **Relevance:** Documents the `Qwen2.5-7B-Instruct` and `Qwen2.5-3B-Instruct` base models stored in `./models/base/` and `./models/base_3b/`, loaded and managed by `src/llm/model_manager.py`.

---

## Summary Table

| # | File | Paper | Authors | Year | Venue |
|---|------|-------|---------|------|-------|
| 1 | `RAG_Lewis_2020_...pdf` | Retrieval-Augmented Generation | Lewis et al. | 2020 | NeurIPS |
| 2 | `QLoRA_Dettmers_2023_...pdf` | QLoRA: Efficient Finetuning of Quantized LLMs | Dettmers et al. | 2023 | NeurIPS |
| 3 | `BM25_Robertson_2009_...pdf` | The Probabilistic Relevance Framework: BM25 and Beyond | Robertson & Zaragoza | 2009 | Found. Trends IR |
| 4 | `RRF_Cormack_2009_...pdf` | Reciprocal Rank Fusion outperforms Condorcet | Cormack et al. | 2009 | SIGIR |
| 5 | `BGE_BAAI_2023_...pdf` | C-Pack: General Chinese Embeddings | Xiao et al. (BAAI) | 2023 | arXiv |
| 6 | `Qwen2.5_Technical_Report_2024.pdf` | Qwen2.5 Technical Report | Qwen Team (Alibaba) | 2024 | arXiv |
