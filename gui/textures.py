"""Async poster image fetcher and GUI-thread OpenGL texture cache."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import queue
import ssl
from typing import Optional
import urllib.request

from imgui_bundle import hello_imgui


class PosterTextureCache:
    """Downloads poster images in worker threads and uploads OpenGL textures on the GUI thread."""

    def __init__(self, max_workers: int = 6, max_cached: int = 240) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="PosterFetch")
        self._ready_queue: queue.Queue[tuple[str, Optional[bytes]]] = queue.Queue()
        self._textures: dict[str, hello_imgui.ImageAndSize] = {}
        self._failed: set[str] = set()
        self._inflight: set[str] = set()
        self._order: list[str] = []
        self._max_cached = max_cached
        self._ssl_ctx = ssl._create_unverified_context()

    @property
    def has_pending(self) -> bool:
        return bool(self._inflight) or not self._ready_queue.empty()

    def get(self, url: str) -> Optional[hello_imgui.ImageAndSize]:
        if not url:
            return None
        tex = self._textures.get(url)
        if tex is not None:
            return tex
        if url in self._failed or url in self._inflight:
            return None
        self._inflight.add(url)
        self._executor.submit(self._fetch, url)
        return None

    def _fetch(self, url: str) -> None:
        data: Optional[bytes] = None
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, context=self._ssl_ctx, timeout=6) as resp:
                data = resp.read()
        except Exception:
            data = None
        self._ready_queue.put((url, data))

    def pump_uploads(self, max_per_frame: int = 6) -> int:
        uploaded = 0
        while uploaded < max_per_frame:
            try:
                url, raw = self._ready_queue.get_nowait()
            except queue.Empty:
                break
            self._inflight.discard(url)
            if not raw:
                self._failed.add(url)
                continue
            try:
                img = hello_imgui.image_and_size_from_encoded_data(raw, cache_key=url)
                if img and img.texture_id:
                    self._textures[url] = img
                    self._order.append(url)
                    uploaded += 1
                    if len(self._order) > self._max_cached:
                        old_url = self._order.pop(0)
                        self._textures.pop(old_url, None)
                else:
                    self._failed.add(url)
            except Exception:
                self._failed.add(url)
        return uploaded

    def clear_failures(self) -> None:
        self._failed.clear()

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
