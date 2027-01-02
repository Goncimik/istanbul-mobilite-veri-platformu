import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    median_absolute_error,
    r2_score
)
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor

SEED = 42

NUM = [
    "hiz_mevcut", "arac_mevcut",
    "hiz_lag1", "hiz_lag3",
    "hiz_lag24", "hiz_lag168",
    "arac_lag1", "arac_lag3",
    "arac_lag24", "arac_lag168",
    "hiz_ort_3s", "hiz_ort_6s",
    "saat", "hafta_gunu", "ay",
    "hafta_sonu", "resmi_tatil",
    "yogun_saat", "hiz_lag23",
    "hiz_lag167"
]

FLAGS = [
    c for c in NUM
    if "_lag" in c or "_ort_" in c
]

class Preprocessor:

    def fit(self, df):
        self.kopru_medyan = df.groupby(
            "kopru"
        )[NUM].median()

        self.genel_medyan = df[NUM].median()
        self.kopruler = sorted(df["kopru"].unique())

        assert self.genel_medyan.notna().all()
        return self

    def transform(self, df):
        x = df[NUM].copy().astype(float)

        for c in FLAGS:
            x[c + "_eksik"] = x[c].isna().astype(int)

        for c in NUM:
            x[c] = x[c].fillna(
                df["kopru"].map(self.kopru_medyan[c])
            )
            x[c] = x[c].fillna(self.genel_medyan[c])

        for kopru in self.kopruler:
            x["kopru_" + kopru] = (
                df["kopru"] == kopru
            ).astype(int)

        assert np.isfinite(x.to_numpy()).all()
        return x

def model_olustur(ad, param):

    if ad == "B5_Ridge":
        return make_pipeline(
            StandardScaler(),
            Ridge(**param)
        )

    if ad == "RandomForest":
        return RandomForestRegressor(
            random_state=SEED,
            n_jobs=2,
            **param
        )

    if ad == "XGBoost":
        return XGBRegressor(
            objective="reg:squarederror",
            tree_method="hist",
            random_state=SEED,
            n_jobs=2,
            verbosity=0,
            **param
        )

    if ad == "LightGBM":
        return LGBMRegressor(
            random_state=SEED,
            n_jobs=2,
            verbosity=-1,
            deterministic=True,
            force_col_wise=True,
            **param
        )

    raise ValueError(ad)

def metrikler(y, p):
    return {
        "mae": mean_absolute_error(y, p),
        "rmse": np.sqrt(mean_squared_error(y, p)),
        "r2": r2_score(y, p),
        "medae": median_absolute_error(y, p)
    }
