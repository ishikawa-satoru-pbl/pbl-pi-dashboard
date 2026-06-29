# collect_gesture.py  ― 学生PC（mp311環境）で実行
import csv, cv2, mediapipe as mp
from pathlib import Path

CSV_FILE = Path("gesture_data.csv")
LABELS   = {"g": "グー", "c": "チョキ", "p": "パー"}

mp_hands = mp.solutions.hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
cap      = cv2.VideoCapture(0)
cols     = [f"lm{i}_{c}" for i in range(21) for c in ["x", "y", "z"]]

with open(CSV_FILE, "w", newline="") as f:
    csv.writer(f).writerow(cols + ["label"])

collecting, count = None, 0
print("カメラウィンドウでキーを押す：g=グー / c=チョキ / p=パー / Space=停止 / q=終了")

while True:
    ret, frame = cap.read()
    if not ret:
        break
    result = mp_hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    if result.multi_hand_landmarks and collecting:
        lm = result.multi_hand_landmarks[0].landmark
        wrist = lm[0]
        # 手首を原点に正規化
        row = [coord for p in lm for coord in [p.x - wrist.x, p.y - wrist.y, p.z - wrist.z]]
        with open(CSV_FILE, "a", newline="") as f:
            csv.writer(f).writerow(row + [collecting])
        count += 1
        mp.solutions.drawing_utils.draw_landmarks(
            frame, result.multi_hand_landmarks[0], mp.solutions.hands.HAND_CONNECTIONS)

    status = f"収集中: {collecting} ({count})" if collecting else "待機中（キーを押す）"
    cv2.putText(frame, status, (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 220, 0), 2)
    cv2.imshow("Gesture Collector", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord("q"):
        break
    if key == ord(" "):
        collecting = None
    for k, label in LABELS.items():
        if key == ord(k):
            collecting = label
            print(f"→ [{label}] 収集開始")

cap.release()
cv2.destroyAllWindows()
print(f"収集完了: {count} サンプル → {CSV_FILE}")
