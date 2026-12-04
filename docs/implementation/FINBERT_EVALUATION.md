# Actual local FinBERT benchmark

Evaluated4 December 2026. This is measured retrospective Indian financial-news
evidence, separate from fixture tests and current-news acceptance.

Model: [ProsusAI/finbert](https://huggingface.co/ProsusAI/finbert), revision
`0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`. The 437,965,908-byte safetensors file
passed SHA256 `e5897858ff819aad7629b96ce521ae5477952d03634ef5dd30ed2d76357a9f00`.
Local tokenizer/config assets are pinned to the same revision. Loading uses
local_files_only, use_safetensors and trust_remote_code=False. The private-use gate
is enabled for this user's noncommercial local research. The model card declares
CC-BY-NC-SA4.0; no public hosting, redistribution or fine-tuning was performed.

Reference corpus: the authors' [SEntFiN1.0](https://github.com/pyRis/SEntFiN), pinned
at `eba43610fe3cb57a3e5773cd6c037da1f8992ad5`, repository MIT license retained locally.
CSV SHA256 `570af7ba58f724f3fcc414dd5ba80da5b1a3b342134d76c6ebdf53a32c54a92f`.
These are published human entity-sentiment annotations, not generated labels or
Marketaux/vendor sentiment used as ground truth.

Preparation starts with10,753 headlines. Excluded1,226 conflicting entity-label rows,
59 duplicate headlines and13 malformed annotation dictionaries. No malformed labels
were repaired or invented. Among usable unique unanimous-label headlines, class
counts were2,698 negative,3,409 neutral,3,348 positive. Deterministic SHA256 ordering
selected100 per class, 300 total, before inference. All sampled original IDs and
annotation strings are retained in the ignored labelled-evaluation.json.

| Measured metric | Value |
| --- | ---: |
| Balanced accuracy | 0.753333 |
| Macro F1 | 0.754897 |
| Multiclass log loss | 0.690745 |
| Correct / evaluated | 226 / 300 |

Confusion matrix: rows are human labels, columns are model predictions.

| Actual / predicted | Negative | Neutral | Positive |
| --- | ---: | ---: | ---: |
| Negative | 79 | 14 | 7 |
| Neutral | 10 | 73 | 17 |
| Positive | 4 | 22 | 74 |

The model was frozen; no fine-tuning, threshold selection or benchmark-driven model
selection occurred. Balanced sampling does not measure natural sentiment prevalence.
Conflicting multi-entity headlines are excluded because the current adapter classifies
the headline/excerpt as a whole. It cannot establish different sentiments for two
companies in the same article. Historical headlines do not certify current Indian
news, languages beyond English or publisher coverage. The published FinBERT card
lists Financial PhraseBank training; undocumented pretraining overlap cannot be
ruled out. No current Marketaux news was assigned invented human labels.

Dependencies installed locally include transformers, torch, safetensors and the
research stack(scikit-learn,XGBoost,SHAP), plus optional LightGBM. Frozen local
adapter inference also passed and attaches RETROSPECTIVE_BENCHMARK_EVALUATED with
these metrics/scope. The local model path/revision/evaluation path are configured
only in ignored backend/.env. Fixture browser/unit servers disable all three.

Reproduce from backend after optional dependencies are installed:

```powershell
python -m scripts.setup_finbert
python -m scripts.evaluate_finbert --csv ../research-datasets/sentfin/eba43610fe3cb57a3e5773cd6c037da1f8992ad5/SEntFiN.csv --model-path ../research-artifacts/finbert/0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031 --revision 0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031 --output ../research-artifacts/finbert-evaluation/report.json
```

The checked-in FINBERT_BENCHMARK.json contains the measured aggregate report.
Local source texts, model weights and per-item predictions remain ignored artifacts.
The first monolithic download stalled; a resumable range download completed with
the exact full-file checksum. No unsafe pickle model fallback was used.
