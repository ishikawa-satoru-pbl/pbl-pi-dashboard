# train_gesture.py  ― 学生PC（mp311環境）で実行
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

df = pd.read_csv("gesture_data.csv")
X, y = df.drop("label", axis=1), df["label"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = KNeighborsClassifier(n_neighbors=5)
model.fit(X_train, y_train)

print(classification_report(y_test, model.predict(X_test)))
joblib.dump(model, "gesture_model.pkl")
print("モデル保存 → gesture_model.pkl")
