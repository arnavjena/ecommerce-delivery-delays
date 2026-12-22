"""Inputs are limited to fields known at approval."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

CATEGORIES = ["destination", "origin", "weekday", "month"]
NUMBERS = ["items", "sellers", "amount", "shipping", "kilos", "days_promised"]
FEATURES = CATEGORIES + NUMBERS


def split(d):
    a = d.approved
    return (
        d[(a < "2018-04-01") & (d.delivered < "2018-04-01")],
        d[(a >= "2018-04-01") & (a < "2018-06-01") & (d.delivered < "2018-07-01")],
        d[(a >= "2018-07-01") & (a < "2018-09-01")],
    )


def models():
    candidates = {
        "Logistic regression": LogisticRegression(max_iter=800),
        "Random forest": RandomForestClassifier(
            n_estimators=100,
            min_samples_leaf=12,
            max_depth=14,
            n_jobs=3,
            random_state=42,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=120, max_depth=4, learning_rate=0.06, n_jobs=3, random_state=42
        ),
    }
    for name, model in candidates.items():
        prep = ColumnTransformer(
            [
                (
                    "numbers",
                    make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                    NUMBERS,
                ),
                ("categories", OneHotEncoder(handle_unknown="ignore"), CATEGORIES),
            ]
        )
        candidates[name] = make_pipeline(prep, model)
    return candidates


def flags(days, risk):
    groups = pd.Series(risk).groupby(np.asarray(days))
    return groups.rank(method="first", ascending=False) <= np.ceil(
        groups.transform("size") * 0.1
    )


def score(d, risk):
    mask = flags(d.approved.dt.date, risk).to_numpy()
    hits = int(d.late.to_numpy()[mask].sum())
    return dict(
        orders=len(d),
        late=int(d.late.sum()),
        alerts=int(mask.sum()),
        found=hits,
        precision=hits / mask.sum(),
        recall=hits / d.late.sum(),
        average_precision=average_precision_score(d.late, risk),
    )
