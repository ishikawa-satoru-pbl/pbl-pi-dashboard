# osc_sender.py  ― 学生PC（mp311環境）で実行
import cv2
import mediapipe as mp
from pythonosc import udp_client
import time
import joblib, numpy as np, pandas as pd
from pathlib import Path

# ==================== 【設定項目】学生が書き換える部分 ====================
TARGET_IP   = "192.168.X.X"   # 送信先のIPアドレス（Pi の IP に書き換える）
TARGET_PORT = 12000
# =========================================================================

# モデルが存在すれば読み込む（なければ None）
_gesture_model = joblib.load("gesture_model.pkl") if Path("gesture_model.pkl").exists() else None

def classify_gesture(landmarks):
    """21点ランドマークから独自ジェスチャーを分類する。モデルなしの場合は None を返す。"""
    if _gesture_model is None:
        return None
    wrist = landmarks[0]
    feat  = np.array([[coord for p in landmarks
                       for coord in [p.x - wrist.x, p.y - wrist.y, p.z - wrist.z]]])
    feat_df = pd.DataFrame(feat, columns=_gesture_model.feature_names_in_)
    return _gesture_model.predict(feat_df)[0]

def main():
    print(f"OSC 送信クライアントを初期化しています... 送信先: {TARGET_IP}:{TARGET_PORT}")
    try:
        client = udp_client.SimpleUDPClient(TARGET_IP, TARGET_PORT)
    except Exception as e:
        print(f"OSCクライアント初期化エラー: {e}")
        return

    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
    mp_drawing = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("エラー: カメラを起動できませんでした。")
        return

    print("\n---------------------------------------------------------")
    print("MediaPipe OSC Sender が起動しました。")
    print("カメラ映像上で手を認識すると、ジェスチャーデータを送信します。")
    print("【操作方法】'q' キーを押すと終了します。")
    print("---------------------------------------------------------")

    prev_send_time = 0
    send_interval  = 0.02  # 送信周期（約50Hz）

    while cap.isOpened():
        success, image = cap.read()
        if not success:
            continue

        image    = cv2.flip(image, 1)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results  = hands.process(image_rgb)
        image    = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)

        gesture = "Unknown"
        wrist_x = 0.5
        wrist_y = 0.5

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                wrist   = hand_landmarks.landmark[0]
                wrist_x = wrist.x
                wrist_y = wrist.y

                # ★簡易ジェスチャー判定ロジック（グー・パー判定）★
                # 指の先端（TIP）と第2関節（PIP）のY座標を比較して、指が折れているか判定する。
                # MediaPipeのY座標は、画像の上端が 0.0、下端が 1.0（下に行くほど値が大きい）。
                is_index_folded  = hand_landmarks.landmark[8].y  > hand_landmarks.landmark[6].y
                is_middle_folded = hand_landmarks.landmark[12].y > hand_landmarks.landmark[10].y
                is_ring_folded   = hand_landmarks.landmark[16].y > hand_landmarks.landmark[14].y
                is_pinky_folded  = hand_landmarks.landmark[20].y > hand_landmarks.landmark[18].y
                folded_count = sum([is_index_folded, is_middle_folded, is_ring_folded, is_pinky_folded])

                if folded_count >= 3:
                    gesture = "Fist"
                elif folded_count <= 1:
                    gesture = "Open"
                else:
                    gesture = "Unknown"

                cv2.putText(image, f"Gesture: {gesture}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
                cv2.putText(image, f"WristX: {wrist_x:.2f}, WristY: {wrist_y:.2f}", (10, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2, cv2.LINE_AA)

                current_time = time.time()
                if current_time - prev_send_time >= send_interval:
                    prev_send_time = current_time
                    custom = classify_gesture(hand_landmarks.landmark)
                    gesture_to_send = custom if custom else gesture   # 独自分類を優先
                    client.send_message("/mediapipe/gesture", [gesture_to_send, wrist_x, wrist_y])

        cv2.imshow("MediaPipe Hand Tracking (OSC Sender)", image)
        if cv2.waitKey(5) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    hands.close()

if __name__ == "__main__":
    main()
