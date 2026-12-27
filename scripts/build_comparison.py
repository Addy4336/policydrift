"""Export the two reviewed SVANidhi passages for the static comparison page."""

import json
from pathlib import Path

import yaml

from policydrift.ingest.registry import load_registry
from policydrift.retrieval.search import load_chunks

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "web/src/lib/svanidhi.json"


def comparison() -> list[dict[str, object]]:
    facts = yaml.safe_load((ROOT / "data/facts.yaml").read_text(encoding="utf-8"))
    fact = next(f for f in facts if f["id"] == "svanidhi-second-loan")
    scheme = load_registry(ROOT / "data/schemes.yaml")[fact["scheme"]]
    chunks = {c.chunk_id: c for c in load_chunks(ROOT / "data/processed/chunks.jsonl")}
    versions = []
    for period in ("old", "current"):
        entry = fact[period]
        evidence = entry["evidence"][0]
        chunk = chunks[evidence["chunk_id"]]
        paragraph = next(p for p in chunk.text.split("\n\n") if evidence["quote"] in p)
        version = scheme.version(entry["version"])
        versions.append(
            {
                "version": version.id,
                "start": str(version.effective_from),
                "end": str(version.effective_to) if version.effective_to else None,
                "amount": entry["value"],
                "passage": paragraph,
                "quote": evidence["quote"],
                "url": chunk.source_url,
                "published": str(chunk.posted_on),
            }
        )
    return versions


if __name__ == "__main__":
    if OUTPUT.exists() and len(json.loads(OUTPUT.read_text(encoding="utf-8"))) > 2:
        raise SystemExit("Reviewed updates exist. Use scripts.policy_update to append versions.")
    OUTPUT.write_text(
        json.dumps(comparison(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
