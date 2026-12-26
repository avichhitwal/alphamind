from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression


def make_models(random_state=42):
    logistic = {}
    for c in (0.01, 0.1, 1.0, 10.0):
        logistic[f"logistic_c={c}"] = Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(C=c, max_iter=500, random_state=random_state)),
        ])
    forest = {}
    for depth in (3, 5, 8):
        for leaf in (10, 30, 100):
            forest[f"forest_depth={depth}_leaf={leaf}"] = RandomForestClassifier(
                n_estimators=100, max_depth=depth, min_samples_leaf=leaf,
                random_state=random_state, n_jobs=1)
    boosting = {}
    for depth in (3, 5):
        for rate in (0.03, 0.1):
            boosting[f"hist_depth={depth}_rate={rate}"] = HistGradientBoostingClassifier(
                max_depth=depth, learning_rate=rate, max_iter=100,
                random_state=random_state)
    models = {"dummy": DummyClassifier(strategy="most_frequent")}
    models.update(logistic)
    models.update(forest)
    models.update(boosting)
    return models
