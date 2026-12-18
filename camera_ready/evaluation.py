"""Evaluation-only utilities kept outside the prediction boundary."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, Tuple


Edge = Tuple[str, str]


@dataclass(frozen=True)
class EdgeMetrics:
    precision: float
    recall: float
    f1: float
    tp: int
    fp: int
    fn: int

    def to_dict(self) -> dict:
        return asdict(self)


def evaluate_edges(predicted_edges: Iterable[Edge], truth_edges: Iterable[Edge]) -> EdgeMetrics:
    """Compare a completed prediction with separately supplied annotations."""
    predicted = set(predicted_edges)
    truth = set(truth_edges)
    tp = len(predicted & truth)
    fp = len(predicted - truth)
    fn = len(truth - predicted)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    return EdgeMetrics(precision, recall, f1, tp, fp, fn)
