import numpy as np
import pandas as pd
import pytest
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


@pytest.mark.parametrize("entry, exit, expected", [(110.0, 121.0, 1), (110.0, 99.0, 0), (110.0, 110.0, 0)])
def test_forward_label_sign_and_zero(entry, exit, expected):
    prices = {1: np.array([[100.0], [entry], [exit]])}
    data = pd.DataFrame([{"seed": 1, "day": 0, "asset": 0}])
    labeled = add_forward_labels(data, prices, horizon=1)
    assert labeled.iloc[0].forward_return == pytest.approx(exit / entry - 1)
    assert labeled.iloc[0].label == expected


def test_incomplete_and_multiple_terminal_rows_are_removed():
    prices = {1: np.array([[100.0] * 2] * 8, dtype=float)}
    data = pd.DataFrame([{"seed": 1, "day": day, "asset": asset}
                         for day in (5, 6, 7) for asset in (0, 1)])
    labeled = add_forward_labels(data, prices, horizon=5)
    assert labeled.empty


def test_multiple_assets_and_seeds_and_horizon_five():
    prices = {
        1: np.array([[100, 100], [110, 90], [121, 99], [132, 108], [143, 117], [154, 126], [165, 135]], dtype=float),
        2: np.array([[200, 200], [220, 180], [242, 198], [264, 216], [286, 234], [308, 252], [330, 270]], dtype=float),
    }
    data = pd.DataFrame([{"seed": seed, "day": 0, "asset": asset} for seed in (1, 2) for asset in (0, 1)])
    labeled = add_forward_labels(data, prices, horizon=5)
    assert len(labeled) == 4
    assert set(labeled.label) == {1}


@pytest.mark.parametrize("horizon", [0, -1, 1.5, True])
def test_invalid_horizon_is_rejected(horizon):
    with pytest.raises(ValueError):
        add_forward_labels(pd.DataFrame([{"seed": 1, "day": 0, "asset": 0}]),
                           {1: np.ones((5, 1))}, horizon=horizon)


def test_duplicate_prediction_key_is_rejected():
    rows = pd.DataFrame([
        {"seed": 851, "day": 60, "asset": 0, "probability": 0.2},
        {"seed": 851, "day": 60, "asset": 0, "probability": 0.8},
    ])
    with pytest.raises(ValueError, match="duplicate prediction key"):
        build_ml_scores(rows)


@pytest.mark.parametrize("changes", [
    {"probability": np.nan},
    {"probability": np.inf},
    {"probability": -0.1},
    {"probability": 1.1},
])
def test_invalid_probability_is_rejected(changes):
    rows = pd.DataFrame([{"seed": 851, "day": 60, "asset": 0, "probability": 0.5}])
    rows.loc[0, changes.keys()] = list(changes.values())
    with pytest.raises(ValueError):
        build_ml_scores(rows)


def test_missing_prediction_columns_empty_and_missing_seed_are_explicit():
    with pytest.raises(ValueError, match="missing required columns"):
        build_ml_scores(pd.DataFrame([{"seed": 851, "day": 60, "probability": 0.5}]))
    with pytest.raises(ValueError, match="empty"):
        build_ml_scores(pd.DataFrame(columns=["seed", "day", "asset", "probability"]))
    scores = build_ml_scores(pd.DataFrame([{"seed": 851, "day": 60, "asset": 0, "probability": 0.5}]))
    with pytest.raises(ValueError, match="no ML scores for seed"):
        simulate_ml([[100.0]], 852, scores)


def test_missing_decision_day_and_missing_asset_are_explicit():
    scores = {851: {61: {0: 0.9}}}
    with pytest.raises(ValueError, match="no ML scores for decision day"):
        simulate(prices=[[100.0] for _ in range(62)], strategy="ml", start=60, lookback=60,
                 ml_scores=scores[851], end=61)
    scores = {851: {60: {0: 0.9}}}
    with pytest.raises(ValueError, match="exactly assets"):
        simulate(prices=[[100.0] * 2 for _ in range(62)], strategy="ml", start=60,
                 lookback=60, ml_scores=scores[851], end=61)


def test_below_threshold_ml_selection_is_legitimate_cash():
    prices = [[100.0] * 2 for _ in range(62)]
    result = simulate(prices, strategy="ml", ml_scores={60: {0: 0.1, 1: 0.1}},
                      ml_threshold=0.55, start=60, lookback=60, end=61)
    assert not result["trades"]
