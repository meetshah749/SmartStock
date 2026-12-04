"""Explicit pinned safetensors-only local setup; no cloud inference or remote code."""

import hashlib
import json

from app.core.config import ROOT_DIR

MODEL_REVISION = "0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031"
MODEL_SHA256 = "e5897858ff819aad7629b96ce521ae5477952d03634ef5dd30ed2d76357a9f00"
DATASET_REVISION = "eba43610fe3cb57a3e5773cd6c037da1f8992ad5"


def main():
    import httpx
    from huggingface_hub import snapshot_download

    directory = ROOT_DIR / "research-artifacts" / "finbert" / MODEL_REVISION
    snapshot_download(
        "ProsusAI/finbert",
        revision=MODEL_REVISION,
        local_dir=directory,
        allow_patterns=[
            "config.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
            "vocab.txt",
            "model.safetensors",
            "README.md",
        ],
        max_workers=2,
    )
    digest = hashlib.sha256((directory / "model.safetensors").read_bytes()).hexdigest()
    if digest != MODEL_SHA256:
        raise ValueError("Pinned model SHA256 mismatch; model must not be activated")
    (directory / "provenance.json").write_text(
        json.dumps(
            {
                "model": "ProsusAI/finbert",
                "revision": MODEL_REVISION,
                "sha256": digest,
                "license": "CC-BY-NC-SA-4.0",
            },
            indent=2,
        )
    )
    dataset = ROOT_DIR / "research-datasets" / "sentfin" / DATASET_REVISION
    dataset.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        for name in ["SEntFiN.csv", "LICENSE", "README.md"]:
            response = client.get(
                f"https://raw.githubusercontent.com/pyRis/SEntFiN/{DATASET_REVISION}/{name}"
            )
            response.raise_for_status()
            (dataset / name).write_bytes(response.content)
    (dataset / "provenance.json").write_text(
        json.dumps(
            {
                "source": "https://github.com/pyRis/SEntFiN",
                "revision": DATASET_REVISION,
                "license": "MIT",
                "csv_sha256": hashlib.sha256((dataset / "SEntFiN.csv").read_bytes()).hexdigest(),
            },
            indent=2,
        )
    )
    print(
        json.dumps(
            {
                "model_path": str(directory),
                "revision": MODEL_REVISION,
                "sha256_verified": True,
                "dataset_path": str(dataset),
                "scope": "Private noncommercial research only. No fine-tuning performed.",
            }
        )
    )


if __name__ == "__main__":
    main()
