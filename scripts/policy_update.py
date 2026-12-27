"""Review one English PIB stream. Only approval writes to the comparison timeline."""

import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import typer

from policydrift.ingest.manifest import load_manifest, verify_sources
from policydrift.ingest.pib import parse_pib
from scripts.build_comparison import OUTPUT, ROOT, comparison

RAW = ROOT / "data/raw"
app = typer.Typer()
Row = dict[str, Any]


def encode(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def replay_base(output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as f:
        f.write(encode([{**comparison()[0], "end": None}]))


def snapshot(prid: str) -> tuple[str, str, str, str]:
    url = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=" + prid
    matches = [
        s
        for s in load_manifest(RAW / "manifest.jsonl")
        if s.url == url
        and s.scheme == "pm-svanidhi"
        and s.language == "en"
        and s.release_id == prid
        and prid.isdecimal()
    ]
    if len(matches) != 1 or verify_sources(matches, RAW):
        raise ValueError("Expected one verified English PM SVANidhi snapshot")
    source = matches[0]
    raw = (RAW / source.path).read_text(encoding="utf-8")
    return raw, source.sha256, source.version, str(parse_pib(raw).posted_on)


def propose(output: Path, prid: str, start: str, amount: int, quote: str) -> Row:
    history = json.loads(output.read_text(encoding="utf-8"))
    previous = history[-1]
    raw, digest, version, published = snapshot(prid)
    old, old_digest, old_version, _ = snapshot(previous["url"].split("=")[-1])
    if previous["quote"] not in old or previous["version"] != old_version:
        raise ValueError("Previous snapshot does not match the timeline")
    if (
        previous["end"] is not None
        or date.fromisoformat(start) <= date.fromisoformat(previous["start"])
        or published <= previous["published"]
        or start != date.fromisoformat(start).isoformat()
        or any(row["version"] == version for row in history)
        or digest == old_digest
    ):
        raise ValueError("Expected a distinct later version and date")
    if (
        amount <= 0
        or amount == previous["amount"]
        or raw.count(quote) != 1
        or not re.search(rf"₹{amount:,}(?![\d,])", quote)
        or "second" not in quote.lower()
    ):
        raise ValueError("Provide a unique second-loan quote containing the changed amount")
    if "\n" in quote:
        raise ValueError("Select a quote within a single line")
    passage = next(p for p in raw.split("\n\n") if quote in p)
    proposed = dict(
        version=version,
        start=start,
        end=None,
        amount=amount,
        passage=passage,
        quote=quote,
        url="https://www.pib.gov.in/PressReleasePage.aspx?PRID=" + prid,
        published=published,
    )
    change = dict(previous=previous, previous_sha256=old_digest, proposed=proposed, sha256=digest)
    return {"id": hashlib.sha256(encode(change).encode()).hexdigest(), **change}


def approve(output: Path, candidate: Row, reviewer: str) -> bool:
    if not reviewer.strip():
        raise ValueError("A reviewer is required")
    lock = output.with_suffix(".lock")
    with lock.open("x"):
        pass
    try:
        rows = json.loads(output.read_text(encoding="utf-8"))
        if any(r.get("approval_id") == candidate["id"] for r in rows):
            return False
        new = candidate["proposed"]
        verified = propose(
            output, new["url"].split("=")[-1], new["start"], new["amount"], new["quote"]
        )
        if verified != candidate:
            raise ValueError("Source or proposal changed since review")
        rows[-1]["end"] = str(date.fromisoformat(new["start"]) - timedelta(days=1))
        rows.append(
            {
                **new,
                "approval_id": candidate["id"],
                "reviewer": reviewer.strip(),
                "sha256": candidate["sha256"],
            }
        )
        with NamedTemporaryFile("w", encoding="utf-8", dir=output.parent, delete=False) as f:
            f.write(encode(rows))
        Path(f.name).replace(output)
        return True
    finally:
        lock.unlink()


@app.command()
def stage(prid: str, start: str, amount: int, quote: str) -> None:
    """Save a review packet without changing the site."""
    packet = propose(OUTPUT, prid, start, amount, quote)
    path = ROOT / ".cache" / f"proposal-{packet['id']}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(encode(packet), encoding="utf-8")
    typer.echo(path)


@app.command()
def publish(packet: Path, reviewer: str, approve_id: str) -> None:
    """Confirm the exact reviewed change by its full ID."""
    candidate = json.loads(packet.read_text(encoding="utf-8"))
    if approve_id != candidate["id"]:
        raise typer.BadParameter("Approval ID does not match")
    typer.echo("Published" if approve(OUTPUT, candidate, reviewer) else "Already published")


@app.command()
def replay() -> None:
    """Simulate the historical approval in isolation."""
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        output = Path(directory) / "timeline.json"
        replay_base(output)
        change = propose(
            output, "2161157", "2025-08-27", 25000, "second tranche loans increased up to ₹25,000"
        )
        typer.echo(encode(change))
        approve(output, change, "simulation")
        if approve(output, change, "simulation"):
            raise RuntimeError("Duplicate publication")
        typer.echo("Replayed once. Duplicate ignored. Site unchanged.")


if __name__ == "__main__":
    app()
