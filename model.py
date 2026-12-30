"""預測模型定義。autoresearch 只能修改這個檔案。

所有會從資料學習的步驟（補值、標準化）都放在 Pipeline 內，
交叉驗證時只會在訓練折上 fit。
"""
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler


def add_features(X):
    """加入有明確假設的交互作用：年齡與吸菸量、性別、收縮壓。"""
    return X.drop(columns=["diaBP", "currentSmoker"]).assign(
        age_cigs=X["age"] * X["cigsPerDay"],
        age_male=X["age"] * X["male"],
        age_sysBP=X["age"] * X["sysBP"],
    )


def build_model():
    """基準模型：中位數補值 + 標準化 + logistic regression。"""
    return make_pipeline(
        FunctionTransformer(add_features),
        make_column_transformer(
            (OneHotEncoder(handle_unknown="ignore"), ["education"]),
            remainder=make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
        ),
        LogisticRegression(C=0.05, l1_ratio=1, solver="saga", random_state=0, max_iter=5000),
    )
