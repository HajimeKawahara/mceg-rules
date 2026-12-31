"""Copy a rule and optional proof project without fetching or executing anything."""
import argparse
import json

from . import copy_to
from .check import RULES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", help="New destination for the fixed files")
    parser.add_argument("--rule", choices=RULES, default="two-witnesses", help="Defaults to two-witnesses")
    parser.add_argument("--proof", action="store_true", help="Include Lean sources and lock files")
    args = parser.parse_args()
    print(json.dumps(copy_to(args.directory, rule=args.rule, proof=args.proof), indent=2))


if __name__ == "__main__":
    main()
