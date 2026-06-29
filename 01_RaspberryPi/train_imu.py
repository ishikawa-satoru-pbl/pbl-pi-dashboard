# train_imu.py  ― Pi で実行
import pandas as pd
import numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib
from pathlib import Path

CSV_FILE   = Path.home() / "pbl_dashboard" / "imu_data.csv"
MODEL_FILE = Path.home() / "pbl_dashboard" / "imu_model.pkl"
WINDOW     = 20   # 約0.67秒分のサンプルを1窓として扱う

df = pd.read_csv(CSV_FILE)

# 窓ごとに特徴量を抽出（平均・標準偏差）
rows = []
for i in range(0, len(df) - WINDOW, WINDOW // 2):
    w = df.iloc[i:i + WINDOW]
    rows.append({
        "roll_mean":  w["roll"].mean(),  "roll_std":  w["roll"].std(),
        "pitch_mean": w["pitch"].mean(), "pitch_std": w["pitch"].std(),
        "yaw_mean":   w["yaw"].mean(),   "yaw_std":   w["yaw"].std(),
        "ax_mean":    w["ax"].mean(),    "ax_std":    w["ax"].std(),
        "ay_mean":    w["ay"].mean(),    "ay_std":    w["ay"].std(),
        "az_mean":    w["az"].mean(),    "az_std":    w["az"].std(),
        "label": w["label"].mode()[0],
    })
feat = pd.DataFrame(rows)
X, y = feat.drop("label", axis=1), feat["label"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = DecisionTreeClassifier(max_depth=5)
model.fit(X_train, y_train)

print(classification_report(y_test, model.predict(X_test)))
joblib.dump(model, MODEL_FILE)
print(f"モデル保存 → {MODEL_FILE}")
