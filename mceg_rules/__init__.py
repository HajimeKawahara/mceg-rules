"""Copy this release's declarations into a new local directory."""
from hashlib import sha256
from pathlib import Path

DECLARATIONS = ("rule.json", "vocabulary.json")
PROOF = ("check.py", "MCEGRules.lean", "lean-toolchain", "lakefile.toml", "lake-manifest.json")


def copy_to(directory, *, rule="two-witnesses", proof=False):
    """Return the byte digests of the files copied. Never update an existing copy."""
    from .check import select

    spec = select(rule)
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for name in DECLARATIONS + (PROOF if proof else ()):
        source = spec.filename(name) if name in DECLARATIONS else name
        data = Path(__file__).with_name(source).read_bytes()
        (path / name).write_bytes(data)
        hashes[name] = sha256(data).hexdigest()
    return hashes
