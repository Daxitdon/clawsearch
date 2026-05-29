from __future__ import annotations
import os
import uvicorn

def main() -> None:
    host = os.getenv("CLAWSEARCH_HOST", "0.0.0.0")
    port = int(os.getenv("CLAWSEARCH_PORT", "8787"))
    uvicorn.run("clawsearch.server:app", host=host, port=port)
