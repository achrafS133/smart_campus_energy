from __future__ import annotations

from typing import Any

import numpy as np

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

TRACK_EXPIRY_FRAMES = 30
IOU_THRESHOLD = 0.3
NEXT_TRACK_ID = 1


class Track:
    def __init__(self, track_id: int, bbox: list[float], confidence: float) -> None:
        self.track_id = track_id
        self.bbox = bbox
        self.confidence = confidence
        self.age = 0
        self.missed_frames = 0
        self.last_seen_bbox = bbox

    def update(self, bbox: list[float], confidence: float) -> None:
        self.bbox = bbox
        self.confidence = confidence
        self.missed_frames = 0
        self.last_seen_bbox = bbox
        self.age += 1

    def mark_missed(self) -> None:
        self.missed_frames += 1
        self.age += 1

    def is_expired(self, max_missed: int) -> bool:
        return self.missed_frames > max_missed


class ByteTracker:
    def __init__(self, iou_threshold: float = IOU_THRESHOLD, track_expiry_frames: int = TRACK_EXPIRY_FRAMES) -> None:
        self.iou_threshold = iou_threshold
        self.track_expiry_frames = track_expiry_frames
        self.tracks: dict[int, Track] = {}
        self._next_id = 1

    def _compute_iou(self, box_a: list[float], box_b: list[float]) -> float:
        x1 = max(box_a[0], box_b[0])
        y1 = max(box_a[1], box_b[1])
        x2 = min(box_a[2], box_b[2])
        y2 = min(box_a[3], box_b[3])
        inter = max(0, x2 - x1) * max(0, y2 - y1)
        area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
        area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
        union = area_a + area_b - inter
        return inter / union if union > 0 else 0.0

    def _match_detections(self, detections: list[dict[str, Any]]) -> tuple[list[tuple[int, int]], list[int], list[int], list[int]]:
        det_bboxes = [d["bbox"] for d in detections]
        track_ids = list(self.tracks.keys())
        track_bboxes = [self.tracks[tid].last_seen_bbox for tid in track_ids]

        if not det_bboxes or not track_bboxes:
            unmatched_dets = list(range(len(det_bboxes)))
            unmatched_track_ids = track_ids if not det_bboxes else []
            return [], unmatched_dets, unmatched_track_ids, []

        iou_matrix = np.zeros((len(det_bboxes), len(track_bboxes)))
        for i, det_bb in enumerate(det_bboxes):
            for j, trk_bb in enumerate(track_bboxes):
                iou_matrix[i, j] = self._compute_iou(det_bb, trk_bb)

        matched: list[tuple[int, int]] = []
        used_dets: set[int] = set()
        used_tracks: set[int] = set()

        for _ in range(min(len(det_bboxes), len(track_bboxes))):
            max_idx = np.unravel_index(np.argmax(iou_matrix), iou_matrix.shape)
            max_iou = iou_matrix[max_idx]
            if max_iou < self.iou_threshold:
                break
            det_idx, trk_idx = int(max_idx[0]), int(max_idx[1])
            matched.append((det_idx, track_ids[trk_idx]))
            used_dets.add(det_idx)
            used_tracks.add(trk_idx)
            iou_matrix[det_idx, :] = -1
            iou_matrix[:, trk_idx] = -1

        unmatched_dets = [i for i in range(len(det_bboxes)) if i not in used_dets]
        unmatched_track_ids = [track_ids[j] for j in range(len(track_bboxes)) if j not in used_tracks]
        return matched, unmatched_dets, unmatched_track_ids, []

    def update(self, detections: list[dict[str, Any]]) -> list[dict[str, Any]]:
        matched, unmatched_dets, unmatched_track_ids, _ = self._match_detections(detections)

        for det_idx, track_id in matched:
            det = detections[det_idx]
            self.tracks[track_id].update(det["bbox"], det["confidence"])

        for tid in unmatched_track_ids:
            self.tracks[tid].mark_missed()

        for det_idx in unmatched_dets:
            det = detections[det_idx]
            new_track = Track(self._next_id, det["bbox"], det["confidence"])
            self.tracks[self._next_id] = new_track
            self._next_id += 1

        expired = [tid for tid, track in self.tracks.items() if track.is_expired(self.track_expiry_frames)]
        for tid in expired:
            del self.tracks[tid]

        active_tracks: list[dict[str, Any]] = []
        for tid, track in self.tracks.items():
            active_tracks.append({
                "track_id": tid,
                "bbox": track.bbox,
                "confidence": track.confidence,
                "age": track.age,
                "missed_frames": track.missed_frames,
            })
        return active_tracks

    def get_active_count(self) -> int:
        return len(self.tracks)

    def reset(self) -> None:
        self.tracks.clear()
        self._next_id = 1
