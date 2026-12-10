"""Open the CommerceMargin scenario workspace on the local machine."""

from pathlib import Path

from decision_engine import compare
from local_server import LocalServer, serve

ROOT = Path(__file__).resolve().parent
PORT = 8766
HTTP_LIMIT = 24_000_000


def run(payload):
    return compare(payload.get("csv"), payload.get("scenario"))


def sample(payload):
    return compare((ROOT / "examples" / "demo.csv").read_text(encoding="utf-8-sig"), payload.get("scenario"))


def create_server(port=PORT):
    return LocalServer(port, run, sample, HTTP_LIMIT, ROOT / "ui")


if __name__ == "__main__":
    serve(__doc__, PORT, run, sample, HTTP_LIMIT, ROOT / "ui")
