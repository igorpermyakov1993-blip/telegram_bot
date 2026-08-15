import requests
import time
import json
import os
from datetime import datetime
import threading
from flask import Flask, request

app = Flask(__name__)

TOKEN = "8694325592:AAF4HW6IvtX-6GFFnscLpJcDMhkcCl_jARg"
CHAT_ID = "502357068"

TASKS_FILE = "tasks.json"

def load_tasks():
    if os.path.exists(TASKS_FILE):
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)

def send_message(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {"chat_id": CHAT_ID, "text": text}
    try:
        response = requests.post(url, data=data)
        return response.ok
    except:
        return False

def check_tasks():
    tasks = load_tasks()
    now = datetime.now().strftime("%H:%M")
    remaining = []
    for task in tasks:
        if task["time"] == now:
            send_message(f"🔔 НАПОМИНАНИЕ: {task['text']}")
        else:
            remaining.append(task)
    if len(remaining) != len(tasks):
        save_tasks(remaining)

@app.route('/')
def home():
    return "Бот работает! Используй /add_task?time=ЧЧ:ММ&text=Задача"

@app.route('/add_task', methods=['GET'])
def add_task():
    time_str = request.args.get('time')
    task_text = request.args.get('text')
    if not time_str or not task_text:
        return "Ошибка: нужны параметры time и text"
    tasks = load_tasks()
    tasks.append({"time": time_str, "text": task_text})
    save_tasks(tasks)
    send_message(f"✅ Новая задача от помощника:\n{time_str} - {task_text}")
    return f"Задача добавлена: {time_str} - {task_text}"

def get_updates(offset=None):
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
    params = {"timeout": 30}
    if offset:
        params["offset"] = offset
    try:
        response = requests.get(url, params=params)
        return response.json().get("result", [])
    except:
        return []

def handle_commands():
    offset = None
    while True:
        updates = get_updates(offset)
        for update in updates:
            offset = update["update_id"] + 1
            if "message" in update and "text" in update["message"]:
                chat_id = update["message"]["chat"]["id"]
                text = update["message"]["text"]
                if chat_id == int(CHAT_ID):
                    process_command(text)
        time.sleep(2)

def process_command(text):
    tasks = load_tasks()
    if text.lower() == "/start":
        send_message("👋 Привет! Я твой бот-напоминалка. Пиши задачи в формате:\n\nНапомни 15:30 Купить хлеб")
        return
    
    if text.lower() == "мои задачи" or text.lower() == "/list":
        if not tasks:
            send_message("📭 У тебя нет активных задач.")
        else:
            msg = "📋 ТВОИ ЗАДАЧИ:\n\n"
            for i, task in enumerate(tasks, 1):
                msg += f"{i}. {task['time']} - {task['text']}\n"
            send_message(msg)
        return
    
    if text.lower().startswith("удали "):
        try:
            num = int(text.split()[1]) - 1
            if 0 <= num < len(tasks):
                removed = tasks.pop(num)
                save_tasks(tasks)
                send_message(f"🗑️ Удалил задачу: {removed['text']}")
            else:
                send_message("❌ Нет задачи с таким номером.")
        except:
            send_message("❌ Используй: удали 1")
        return
    
    if text.lower() == "удали все":
        save_tasks([])
        send_message("🗑️ Все задачи удалены.")
        return
    
    if text.lower().startswith("напомни") or text.lower().startswith("напомнить"):
        parts = text.split(maxsplit=2)
        if len(parts) < 3:
            send_message("❌ Формат: Напомни 15:30 Купить хлеб")
            return
        time_str = parts[1]
        task_text = parts[2]
        if ":" not in time_str:
            send_message("❌ Время должно быть в формате ЧЧ:ММ (например, 15:30)")
            return
        try:
            datetime.strptime(time_str, "%H:%M")
        except:
            send_message("❌ Неправильный формат времени. Используй ЧЧ:ММ")
            return
        tasks.append({"time": time_str, "text": task_text})
        save_tasks(tasks)
        send_message(f"✅ Запомнил! Напомню в {time_str}: {task_text}")
        return
    
    send_message("❌ Не понял команду. Используй:\n- Напомни 15:30 Текст\n- Мои задачи\n- Удали 1\n- Удали все")

def reminder_loop():
    while True:
        check_tasks()
        time.sleep(60)

if __name__ == "__main__":
    send_message("✅ Бот запущен и готов к работе!")
    threading.Thread(target=handle_commands, daemon=True).start()
    threading.Thread(target=reminder_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=10000)
