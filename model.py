"""預測模型定義。autoresearch 只能修改這個檔案。

所有會從資料學習的步驟（補值、標準化）都放在 Pipeline 內，
交叉驗證時只會在訓練折上 fit。
"""
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, SplineTransformer, StandardScaler


CONTINUOUS = ["age", "cigsPerDay", "totChol", "sysBP", "diaBP", "BMI", "heartRate", "glucose"]


def build_model():
    """基準模型：中位數補值 + 標準化 + logistic regression。"""
    return make_pipeline(
        make_column_transformer(
            (OneHotEncoder(handle_unknown="ignore"), ["education"]),
            (make_pipeline(SimpleImputer(strategy="median"), SplineTransformer(n_knots=4, degree=3, knots="quantile")), CONTINUOUS),
            remainder=make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
        ),
        LogisticRegression(C=0.05, max_iter=5000),
    )
