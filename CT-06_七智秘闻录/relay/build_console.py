"""Build an offline relay from a pair of already-published SHA-256 commitments."""
import argparse
import re
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_sha256")
    parser.add_argument("reveal_sha256")
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    if not all(re.fullmatch(r"[0-9a-f]{64}",x) for x in (args.case_sha256,args.reveal_sha256)):
        parser.error("expected two lowercase SHA-256 hex digests")
    here=Path(__file__).resolve().parent
    engine=(here/"engine.js").read_text(encoding="utf-8")
    engine=engine.replace("%%CASEHASH%%",args.case_sha256).replace("%%TRUTHHASH%%",args.reveal_sha256)
    template=(here/"ui.html").read_text(encoding="utf-8")
    args.output.write_text(template.replace("%%ENGINE%%",engine),encoding="utf-8")

if __name__=="__main__":
    main()
