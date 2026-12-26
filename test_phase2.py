import numpy as np
import pandas as pd
from src.features import point_in_time_dataset
from src.labels import add_forward_labels
from src.datasets import build_dataset


def test_point_in_time_feature():
    prices = np.vstack([np.arange(100, 180, dtype=float)] * 2).T
    data = point_in_time_dataset(prices, 1)
    row = data[(data.day == 60) & (data.asset == 0)].iloc[0]
    assert abs(row.ret_5 - (160.0 / 155.0 - 1)) < 1e-9


def test_future_perturbation_does_not_change_past_features():
    prices = np.array([[100 + i + j for j in range(3)] for i in range(100)], dtype=float)
    before = point_in_time_dataset(prices, 1)
    changed = prices.copy()
    changed[61:] *= 2
    after = point_in_time_dataset(changed, 1)
    pd.testing.assert_frame_equal(before[before.day <= 60].reset_index(drop=True), after[after.day <= 60].reset_index(drop=True))


def test_label_uses_entry_t_plus_one():
    prices = {1: np.array([[100.0], [110.0], [121.0], [133.1], [146.41], [161.051], [177.156]])}
    dataset = pd.DataFrame([{"seed": 1, "day": 0, "asset": 0, "feature_available_at": 0}])
    labeled = add_forward_labels(dataset, prices, horizon=5)
    assert labeled.iloc[0].label == 1


def test_ml_score_maps_do_not_mix_seeds():
    predictions = pd.DataFrame([
        {"seed": 851, "day": 60, "asset": 0, "probability": 0.1},
        {"seed": 852, "day": 60, "asset": 0, "probability": 0.9},
    ])
    ml_scores = {}
    for seed, seed_predictions in predictions.groupby("seed"):
        ml_scores[int(seed)] = {}
        for day, group in seed_predictions.groupby("day"):
            ml_scores[int(seed)][int(day)] = {int(row.asset): float(row.probability)
                                               for row in group.itertuples(index=False)}
    assert ml_scores[851][60][0] == 0.1
    assert ml_scores[852][60][0] == 0.9


def test_seed_splits_no_overlap():
    prices = {1: np.array([[100.0] * 3] * 100), 701: np.array([[100.0] * 3] * 100), 851: np.array([[100.0] * 3] * 100)}
    data = build_dataset(prices, horizon=5)
    assert set(data[data.split == "train"].seed) == {1}
    assert set(data[data.split == "validation"].seed) == {701}
    assert set(data[data.split == "test"].seed) == {851}
