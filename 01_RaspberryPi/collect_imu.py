# collect_imu.py  ― Pi で実行
import csv, time, threading
from pathlib import Path
from pythonosc import dispatcher, osc_server

CSV_FILE        = Path.home() / "pbl_dashboard" / "imu_data.csv"
LABELS          = {"s": "静止", "r": "右傾き", "l": "左傾き", "v": "振る"}
COLLECT_SEC     = 5   # 1ラベルあたりの収集時間（秒）

buffer, collecting_label = [], None
latest_accel = {"ax": 0.0, "ay": 0.0, "az": 0.0}  # 直近の加速度を保持

def on_accel(address, ax, ay, az):
    latest_accel["ax"] = ax
    latest_accel["ay"] = ay
    latest_accel["az"] = az

def on_rot(address, roll, pitch, yaw):
    if collecting_label:
        buffer.append([
            time.time(), roll, pitch, yaw,
            latest_accel["ax"], latest_accel["ay"], latest_accel["az"],
            collecting_label,
        ])

d = dispatcher.Dispatcher()
d.map("/sensor/rot",   on_rot)
d.map("/sensor/accel", on_accel)
srv = osc_server.ThreadingOSCUDPServer(("0.0.0.0", 12000), d)
threading.Thread(target=srv.serve_forever, daemon=True).start()

with open(CSV_FILE, "w", newline="") as f:
    csv.writer(f).writerow(["time", "roll", "pitch", "yaw", "ax", "ay", "az", "label"])

print("s=静止 / r=右傾き / l=左傾き / v=振る / q=終了")
while True:
    key = input("ラベル > ").strip().lower()
    if key == "q":
        break
    if key not in LABELS:
        continue
    collecting_label = LABELS[key]
    print(f"[{collecting_label}] 収集中… {COLLECT_SEC}秒")
    time.sleep(COLLECT_SEC)
    collecting_label = None
    with open(CSV_FILE, "a", newline="") as f:
        csv.writer(f).writerows(buffer)
    print(f"  → {len(buffer)} サンプル保存")
    buffer.clear()
