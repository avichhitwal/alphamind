from .features import point_in_time_dataset
from .labels import add_forward_labels
from .splits import seed_split, assert_no_split_overlap


def build_dataset(prices_by_seed, horizon=5):
    frames = []
    for seed, prices in prices_by_seed.items():
        frame = point_in_time_dataset(prices, seed)
        frame = add_forward_labels(frame, prices_by_seed, horizon=horizon)
        frame["split"] = frame.seed.map(seed_split)
        frames.append(frame)
    import pandas as pd
    dataset = pd.concat(frames, ignore_index=True)
    assert_no_split_overlap(dataset)
    return dataset
