from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import os

@dataclass
class Config:
    searxng_url: str = os.getenv("SEARXNG_URL", "http://localhost:8888")
    searxng_engines: str = os.getenv("SEARXNG_ENGINES", "bing,mojeek,duckduckgo")
    cache_dir: Path = Path(os.getenv("WEB_ROUTER_CACHE_DIR", str(Path.home() / ".cache" / "clawsearch")))
    artifacts_dir: Path = Path(os.getenv("WEB_ROUTER_ARTIFACTS_DIR", str(Path.cwd() / "reports" / "testing" / "clawsearch")))
    proxy_host: str | None = os.getenv("PROXY_HOST")
    proxy_port: str | None = os.getenv("PROXY_PORT")
    proxy_username: str | None = os.getenv("PROXY_USERNAME")
    proxy_password: str | None = os.getenv("PROXY_PASSWORD")
    default_region: str = os.getenv("SEARCH_REGION", "US")
    default_lang: str = os.getenv("SEARCH_LANG", "en")

    def proxy_url(self) -> str | None:
        if not (self.proxy_host and self.proxy_port):
            return None
        auth = ""
        if self.proxy_username and self.proxy_password:
            auth = f"{self.proxy_username}:{self.proxy_password}@"
        return f"http://{auth}{self.proxy_host}:{self.proxy_port}"
