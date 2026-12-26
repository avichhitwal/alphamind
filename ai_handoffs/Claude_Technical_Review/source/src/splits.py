def seed_split(seed):
    if 1 <= seed <= 700:
        return "train"
    if 701 <= seed <= 850:
        return "validation"
    if 851 <= seed <= 1000:
        return "test"
    raise ValueError(f"seed {seed} outside declared 1-1000 range")


def assert_no_split_overlap(dataset):
    seen = {}
    for seed, split in dataset[["seed", "split"]].drop_duplicates().itertuples(index=False, name=None):
        if seed in seen and seen[seed] != split:
            raise ValueError("contaminated seed split")
        seen[seed] = split
    for split, seeds in (("train", range(1, 701)), ("validation", range(701, 851)), ("test", range(851, 1001))):
        overlap = set(seeds).intersection(set(dataset.loc[dataset.split != split, "seed"]))
        if overlap:
            raise ValueError(f"contaminated {split} split: {sorted(overlap)[:5]}")
