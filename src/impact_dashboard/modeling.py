from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class StandardScaler:
    feature_names: list[str]
    means: dict[str, float]
    stds: dict[str, float]

    @classmethod
    def fit(cls, frame: pd.DataFrame, feature_names: list[str]) -> "StandardScaler":
        means = {name: float(frame[name].mean()) for name in feature_names}
        stds = {}
        for name in feature_names:
            std = float(frame[name].std(ddof=0))
            stds[name] = std if std > 1e-12 else 1.0
        return cls(feature_names=feature_names, means=means, stds=stds)

    def transform(self, frame: pd.DataFrame) -> np.ndarray:
        arrays = []
        for name in self.feature_names:
            arrays.append(((frame[name] - self.means[name]) / self.stds[name]).to_numpy(dtype=float))
        return np.column_stack(arrays)

    def to_dict(self) -> dict[str, object]:
        return {
            "feature_names": self.feature_names,
            "means": self.means,
            "stds": self.stds,
        }


@dataclass
class RidgeRegressor:
    alpha: float
    feature_names: list[str]
    intercept: float
    coefficients: list[float]

    @classmethod
    def fit(cls, x_train: np.ndarray, y_train: np.ndarray, feature_names: list[str], alpha: float) -> "RidgeRegressor":
        design = np.column_stack([np.ones(len(x_train)), x_train])
        penalty = np.eye(design.shape[1])
        penalty[0, 0] = 0.0
        weights = np.linalg.pinv(design.T @ design + alpha * penalty) @ design.T @ y_train
        return cls(
            alpha=alpha,
            feature_names=feature_names,
            intercept=float(weights[0]),
            coefficients=weights[1:].astype(float).tolist(),
        )

    def predict(self, x_values: np.ndarray) -> np.ndarray:
        coefficients = np.asarray(self.coefficients, dtype=float)
        return self.intercept + x_values @ coefficients

    def feature_importance(self) -> pd.DataFrame:
        importance = pd.DataFrame(
            {
                "feature": self.feature_names,
                "coefficient": self.coefficients,
                "importance": np.abs(np.asarray(self.coefficients, dtype=float)),
            }
        )
        return importance.sort_values("importance", ascending=False).reset_index(drop=True)

    def to_dict(self) -> dict[str, object]:
        return {
            "model_type": "ridge_regression",
            "alpha": self.alpha,
            "feature_names": self.feature_names,
            "intercept": self.intercept,
            "coefficients": self.coefficients,
        }


@dataclass
class KMeansModel:
    n_clusters: int
    feature_names: list[str]
    centroids: list[list[float]]

    @classmethod
    def fit(
        cls,
        x_values: np.ndarray,
        feature_names: list[str],
        n_clusters: int,
        seed: int,
        max_iter: int = 50,
    ) -> tuple["KMeansModel", np.ndarray]:
        if len(x_values) < n_clusters:
            raise ValueError("Need at least as many rows as clusters for K-Means.")

        rng = np.random.default_rng(seed)
        centroid_indices = rng.choice(len(x_values), size=n_clusters, replace=False)
        centroids = x_values[centroid_indices].copy()

        for _ in range(max_iter):
            distances = np.linalg.norm(x_values[:, None, :] - centroids[None, :, :], axis=2)
            labels = distances.argmin(axis=1)
            updated = centroids.copy()
            for cluster_id in range(n_clusters):
                cluster_points = x_values[labels == cluster_id]
                if len(cluster_points) == 0:
                    updated[cluster_id] = x_values[rng.integers(0, len(x_values))]
                else:
                    updated[cluster_id] = cluster_points.mean(axis=0)
            if np.allclose(updated, centroids):
                centroids = updated
                break
            centroids = updated

        distances = np.linalg.norm(x_values[:, None, :] - centroids[None, :, :], axis=2)
        labels = distances.argmin(axis=1)

        return (
            cls(
                n_clusters=n_clusters,
                feature_names=feature_names,
                centroids=centroids.astype(float).tolist(),
            ),
            labels,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "model_type": "kmeans",
            "n_clusters": self.n_clusters,
            "feature_names": self.feature_names,
            "centroids": self.centroids,
        }


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    baseline = np.sum((y_true - np.mean(y_true)) ** 2)
    if baseline <= 1e-12:
        return 0.0
    residual = np.sum((y_true - y_pred) ** 2)
    return float(1.0 - residual / baseline)


def score_to_100(values: np.ndarray, cap: float) -> np.ndarray:
    if cap <= 1e-12:
        return np.zeros_like(values)
    scaled = np.clip(values / cap, 0.0, 1.0) * 100.0
    return scaled


def write_json(path: Path, payload: dict[str, object]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, default=str)
