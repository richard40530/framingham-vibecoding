"""預測模型定義。autoresearch 只能修改這個檔案。

所有會從資料學習的步驟（補值、標準化）都放在 Pipeline 內，
交叉驗證時只會在訓練折上 fit。
"""
from sklearn.compose import make_column_transformer
from sklearn.ensemble import ExtraTreesClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_model():
    """基準模型：中位數補值 + 標準化 + logistic regression。"""
    return make_pipeline(
        make_column_transformer(
            (OneHotEncoder(handle_unknown="ignore"), ["education"]),
            remainder=make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
        ),
        VotingClassifier([
            ("lr", LogisticRegression(C=0.05, max_iter=5000)),
            ("et", ExtraTreesClassifier(n_estimators=500, min_samples_leaf=15, random_state=0, n_jobs=-1)),
        ], voting="soft"),
    )
