# sensor.py
import threading
import numpy as np
import joblib
from collections import deque
from pathlib import Path
from pythonosc import dispatcher, osc_server

_MODEL_FILE   = Path.home() / "pbl_dashboard" / "imu_model.pkl"
_imu_model    = joblib.load(_MODEL_FILE) if _MODEL_FILE.exists() else None
_win_buf      = []
WINDOW        = 20
_latest_accel = [0.0, 0.0, 0.0]  # accel ハンドラが更新、rot ハンドラが参照

# 共有データストア
data = {
    "rot":     {"roll": deque(maxlen=100), "pitch": deque(maxlen=100), "yaw": deque(maxlen=100)},
    "accel":   {"x": deque(maxlen=100), "y": deque(maxlen=100), "z": deque(maxlen=100)},
    "gesture": {"name": "Unknown", "wrist_x": 0.0, "wrist_y": 0.0},
    "buttons": {"a": False, "b": False, "c": False},
    "motion":  "不明",   # IMU動作分類結果
}

def _on_accel(address, ax, ay, az):
    data["accel"]["x"].append(ax)
    data["accel"]["y"].append(ay)
    data["accel"]["z"].append(az)
    _latest_accel[0] = ax
    _latest_accel[1] = ay
    _latest_accel[2] = az

def _on_rot(address, roll, pitch, yaw):
    data["rot"]["roll"].append(roll)
    data["rot"]["pitch"].append(pitch)
    data["rot"]["yaw"].append(yaw)

    if _imu_model is None:
        return
    ax, ay, az = _latest_accel
    _win_buf.append([roll, pitch, yaw, ax, ay, az])
    if len(_win_buf) >= WINDOW:
        w = np.array(_win_buf[-WINDOW:])
        feat = np.array([[
            w[:, 0].mean(), w[:, 0].std(),   # roll
            w[:, 1].mean(), w[:, 1].std(),   # pitch
            w[:, 2].mean(), w[:, 2].std(),   # yaw
            w[:, 3].mean(), w[:, 3].std(),   # ax
            w[:, 4].mean(), w[:, 4].std(),   # ay
            w[:, 5].mean(), w[:, 5].std(),   # az
        ]])
        data["motion"] = _imu_model.predict(feat)[0]

def _on_gesture(address, gesture, wrist_x, wrist_y):
    data["gesture"]["name"]    = gesture
    data["gesture"]["wrist_x"] = wrist_x
    data["gesture"]["wrist_y"] = wrist_y

def _on_button(address, value):
    btn = address.split("/")[-1]
    data["buttons"][btn] = (value > 0.5)

def start(port=12000):
    d = dispatcher.Dispatcher()
    d.map("/sensor/rot",        _on_rot)
    d.map("/sensor/accel",      _on_accel)
    d.map("/mediapipe/gesture", _on_gesture)
    d.map("/button/a",          _on_button)
    d.map("/button/b",          _on_button)
    d.map("/button/c",          _on_button)
    srv = osc_server.ThreadingOSCUDPServer(("0.0.0.0", port), d)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"OSC server listening on port {port}")
