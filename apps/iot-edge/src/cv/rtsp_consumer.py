from __future__ import annotations

import os
import threading
import time
from typing import Any

import numpy as np

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

RTSP_URL = os.getenv("RTSP_URL", "rtsp://localhost:8554/stream")
FRAME_INTERVAL = float(os.getenv("FRAME_INTERVAL", "1.0"))
MAX_RECONNECT_ATTEMPTS = 5
RECONNECT_DELAY = 5


class RTSPConsumer:
    def __init__(self, rtsp_url: str = RTSP_URL, frame_interval: float = FRAME_INTERVAL) -> None:
        self.rtsp_url = rtsp_url
        self.frame_interval = frame_interval
        self.cap: Any = None
        self._running = False
        self._thread: threading.Thread | None = None
        self._latest_frame: np.ndarray | None = None
        self._frame_lock = threading.Lock()
        self._reconnect_attempts = 0

    def _open_stream(self) -> bool:
        try:
            import cv2

            self.cap = cv2.VideoCapture(self.rtsp_url, cv2.CAP_FFMPEG)
            if not self.cap.isOpened():
                logger.error("rtsp_stream_open_failed", url=self.rtsp_url)
                return False
            self._reconnect_attempts = 0
            logger.info("rtsp_stream_opened", url=self.rtsp_url)
            return True
        except ImportError:
            logger.warning("opencv_not_available")
            return False
        except Exception as e:
            logger.error("rtsp_stream_open_error", error=str(e))
            return False

    def _consume_loop(self) -> None:
        while self._running:
            if self.cap is None or not self.cap.isOpened():
                if self._reconnect_attempts >= MAX_RECONNECT_ATTEMPTS:
                    logger.error("rtsp_max_reconnect_attempts_reached")
                    self._running = False
                    break
                self._reconnect_attempts += 1
                logger.info("rtsp_reconnecting", attempt=self._reconnect_attempts)
                if not self._open_stream():
                    time.sleep(RECONNECT_DELAY)
                    continue

            ret, frame = self.cap.read()
            if ret:
                with self._frame_lock:
                    self._latest_frame = frame
                time.sleep(self.frame_interval)
            else:
                logger.warning("rtsp_frame_read_failed")
                self.cap.release()
                self.cap = None
                time.sleep(RECONNECT_DELAY)

    def get_latest_frame(self) -> np.ndarray | None:
        with self._frame_lock:
            return self._latest_frame.copy() if self._latest_frame is not None else None

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._consume_loop, daemon=True)
        self._thread.start()
        logger.info("rtsp_consumer_started")

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        if self.cap:
            self.cap.release()
        logger.info("rtsp_consumer_stopped")

    def is_running(self) -> bool:
        return self._running


class StubFrameGenerator:
    def __init__(self, width: int = 640, height: int = 480, fps: float = 1.0) -> None:
        self.width = width
        self.height = height
        self.fps = fps
        self._frame_count = 0

    def get_frame(self) -> np.ndarray:
        self._frame_count += 1
        return np.random.randint(0, 255, (self.height, self.width, 3), dtype=np.uint8)
