import argparse
import json

from .config import Settings
from .dedup import run_dedup
from .indexer import run_scan


def main():
    parser = argparse.ArgumentParser(prog="nas_indexer")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan")
    for table in ("photos", "videos", "music"):
        sub.add_parser(f"dedup-{table}")
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="0.0.0.0")
    serve.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    if args.cmd == "scan":
        print(json.dumps(run_scan()))
    elif args.cmd.startswith("dedup-"):
        table = args.cmd.split("-", 1)[1]
        print(json.dumps(run_dedup(Settings(), table)))
    elif args.cmd == "serve":
        import uvicorn

        from .api import app

        uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
