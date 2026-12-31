"""Copy this release's declarations into a new local directory."""
from hashlib import sha256
from pathlib import Path

DECLARATIONS = ("rule.json", "vocabulary.json")
PROOF = ("check.py", "MCEGRules.lean", "lean-toolchain", "lakefile.toml", "lake-manifest.json")


def copy_to(directory, *, proof=False):
    """Return the byte digests of the files copied. Never update an existing copy."""
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for name in DECLARATIONS + (PROOF if proof else ()):
        data = Path(__file__).with_name(name).read_bytes()
        (path / name).write_bytes(data)
        hashes[name] = sha256(data).hexdigest()
    return hashes
