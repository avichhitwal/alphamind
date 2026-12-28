import numpy as np
import pandas as pd
from src.features import point_in_time_dataset
from src.labels import add_forward_labels
from src.datasets import build_dataset
from src.train import build_ml_scores, simulate_ml
from alphamind import simulate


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
    # close t -> t+2 would be 10 -> 15 (up); the fill-based return is 20 -> 15 (down)
    prices = {1: np.array([[10.0], [20.0], [15.0], [15.0]])}
    dataset = pd.DataFrame([{"seed": 1, "day": 0, "asset": 0}])
    labeled = add_forward_labels(dataset, prices, horizon=1)
    assert prices[1][1, 0] == 20.0
    assert prices[1][2, 0] == 15.0
    assert labeled.iloc[0].forward_return == -0.25
    assert labeled.iloc[0].label == 0


def test_each_seed_portfolio_uses_only_its_scores():
    seed_picks = ((851, 0), (852, 1))
    rows = [{"seed": seed, "day": t, "asset": a, "probability": 0.9 if a == pick else 0.1}
            for seed, pick in seed_picks for t in range(60, 70) for a in range(3)]
    scores = build_ml_scores(pd.DataFrame(rows))
    assert set(scores) == {851, 852}
    assert set(scores[851]) == set(range(60, 70))
    assert set(scores[852]) == set(range(60, 70))
    for seed, pick in seed_picks:
        for day in range(60, 70):
            assert set(scores[seed][day]) == {0, 1, 2}
            assert scores[seed][day][pick] == 0.9
            assert all(scores[seed][day][a] == 0.1 for a in range(3) if a != pick)
    prices = [[100.0] * 3 for _ in range(71)]
    for seed, pick in ((851, 0), (852, 1)):
        trades = simulate_ml(prices, seed, scores)["trades"]
        assert {x[1] for x in trades} == {pick}


def test_all_assets_bought_when_fill_price_gaps_up():
    prices = [[100.0] * 4 for _ in range(50)]
    prices[21:] = [[105.0] * 4 for _ in range(29)]
    result = simulate(prices, "equal_weight")
    assert {x[1] for x in result["trades"]} == {0, 1, 2, 3}


def test_max_weight_is_enforced():
    prices = [[100.0] * 3 for _ in range(50)]
    result = simulate(prices, "equal_weight", max_weight=0.1)
    assert all(x[3] * x[4] <= 10_000 + 1e-6 for x in result["trades"])


def test_seed_splits_no_overlap():
    prices = {1: np.array([[100.0] * 3] * 100), 701: np.array([[100.0] * 3] * 100), 851: np.array([[100.0] * 3] * 100)}
    data = build_dataset(prices, horizon=5)
    assert set(data[data.split == "train"].seed) == {1}
    assert set(data[data.split == "validation"].seed) == {701}
    assert set(data[data.split == "test"].seed) == {851}
    partitions = [set(data[data.split == split].seed) for split in ("train", "validation", "test")]
    assert all(a.isdisjoint(b) for i, a in enumerate(partitions) for b in partitions[i + 1:])
    assert set().union(*partitions) == set(prices)
