# app.py
# ================================================================
# ここより上は変更不要
# ================================================================
import plotly.graph_objects as go
from dash import Dash, html, dcc
from dash.dependencies import Input, Output
from flask import Response
import json
import weather
import sensor

sensor.start()   # OSC受信スレッドを起動

app = Dash(__name__)

# ================================================================
# 【編集ゾーン A】レイアウト
#   表示したい部品を html.Div(id="xxx") の形でリストに追加する
#   id は下のコールバックと対応させる
# ================================================================
app.layout = html.Div([
    html.H1("PBL ダッシュボード"),
    html.Div(id="weather-box"),
    dcc.Graph(id="rot-graph"),
    html.Div(id="gesture-box"),
    html.Div(id="motion-box"),
    dcc.Interval(id="fast-timer", interval=100),        # センサー：100ms
    dcc.Interval(id="weather-timer", interval=300_000), # 天気：5分
    # ↓ ここに追加していく
])

# ================================================================
# 【編集ゾーン B】コールバック
#   @app.callback(Output("id", "children"), Input("timer", "n_intervals"))
#   の形で、A で追加した id と対応する関数を書く
# ================================================================

@app.callback(Output("weather-box", "children"), Input("weather-timer", "n_intervals"))
def update_weather(n):
    w = weather.get_weather()
    if w is None:
        return html.P("天気データ取得失敗")
    return html.Div([
        html.H2(f"{w['city']} の天気"),
        html.P(f"{w['description']}　{w['temp']:.1f} ℃"),
        html.P(f"湿度 {w['humidity']} %　風速 {w['wind']} m/s"),
    ])

@app.callback(Output("rot-graph", "figure"), Input("fast-timer", "n_intervals"))
def update_rot(n):
    fig = go.Figure()
    for axis in ["roll", "pitch", "yaw"]:
        fig.add_trace(go.Scatter(y=list(sensor.data["rot"][axis]), name=axis, mode="lines"))
    fig.update_layout(title="傾き（roll / pitch / yaw）", yaxis_title="角度 [°]",
                      margin=dict(t=40, b=20))
    return fig

@app.callback(Output("gesture-box", "children"), Input("fast-timer", "n_intervals"))
def update_gesture(n):
    g = sensor.data["gesture"]
    return html.P(f"ジェスチャー：{g['name']}　手首X: {g['wrist_x']:.2f}　Y: {g['wrist_y']:.2f}")

@app.callback(Output("motion-box", "children"), Input("fast-timer", "n_intervals"))
def update_motion(n):
    return html.H2(f"動作：{sensor.data['motion']}", style={"color": "#e67e22"})

# ↑ ここまでが記述例。以降に自分たちのコールバックを追加する

# センサーデータをJSONで公開するAPIエンドポイント（p5.js等から利用可能）
@app.server.route("/data")
def api_data():
    latest = {
        "roll":    list(sensor.data["rot"]["roll"])[-1]  if sensor.data["rot"]["roll"]  else 0,
        "pitch":   list(sensor.data["rot"]["pitch"])[-1] if sensor.data["rot"]["pitch"] else 0,
        "yaw":     list(sensor.data["rot"]["yaw"])[-1]   if sensor.data["rot"]["yaw"]   else 0,
        "gesture": sensor.data["gesture"]["name"],
        "wrist_x": sensor.data["gesture"]["wrist_x"],
        "wrist_y": sensor.data["gesture"]["wrist_y"],
        "motion":  sensor.data["motion"],
    }
    return Response(json.dumps(latest), mimetype="application/json")

# ================================================================
# ここより下は変更不要
# ================================================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=True, use_reloader=False)
