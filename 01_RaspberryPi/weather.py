# weather.py
import requests

API_KEY = "ここにAPIキーを貼り付ける"
CITY    = "Kanazawa,JP"   # 都市名を変更可能

def get_weather():
    url = (
        f"https://api.openweathermap.org/data/2.5/weather"
        f"?q={CITY}&appid={API_KEY}&units=metric&lang=ja"
    )
    try:
        res  = requests.get(url, timeout=5)
        data = res.json()
        if res.status_code != 200:
            print(f"APIエラー {res.status_code}: {data.get('message', data)}")
            return None
        return {
            "city":        data["name"],
            "description": data["weather"][0]["description"],
            "temp":        data["main"]["temp"],
            "humidity":    data["main"]["humidity"],
            "wind":        data["wind"]["speed"],
        }
    except Exception as e:
        print(f"API取得エラー: {e}")
        return None
