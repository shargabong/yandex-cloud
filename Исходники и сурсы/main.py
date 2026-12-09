import json
from pathlib import Path
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="ФиксПоинт — Сервисный центр")
DB_FILE = Path("/opt/fixpoint/data/tickets.json")

if not DB_FILE.exists():
    initial_data = [
        {"id": 101, "device": "Ноутбук Lenovo ThinkPad", "issue": "Замена термопасты и чистка", "client": "Иван П.", "price": 2500, "status": "Готов", "created": "2026-12-08 10:15"},
        {"id": 102, "device": "Смартфон Samsung S23", "issue": "Замена разбитого дисплея", "client": "Анна К.", "price": 11500, "status": "В работе", "created": "2026-12-09 09:30"},
        {"id": 103, "device": "Игровая консоль PS5", "issue": "Не работает порт HDMI", "client": "Дмитрий С.", "price": 4500, "status": "Принят", "created": "2026-12-09 10:05"}
    ]
    DB_FILE.write_text(json.dumps(initial_data, ensure_ascii=False, indent=2), encoding="utf-8")

def load_db():
    return json.loads(DB_FILE.read_text(encoding="utf-8"))

def save_db(data):
    DB_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

class TicketCreate(BaseModel):
    device: str
    issue: str
    client: str
    price: int

class StatusUpdate(BaseModel):
    status: str

@app.get("/api/tickets")
def get_tickets():
    return load_db()

@app.post("/api/tickets")
def create_ticket(ticket: TicketCreate):
    data = load_db()
    new_id = max([t["id"] for t in data], default=100) + 1
    new_item = {
        "id": new_id,
        "device": ticket.device,
        "issue": ticket.issue,
        "client": ticket.client,
        "price": ticket.price,
        "status": "Принят",
        "created": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    data.insert(0, new_item)
    save_db(data)
    return new_item

@app.patch("/api/tickets/{ticket_id}")
def update_status(ticket_id: int, body: StatusUpdate):
    data = load_db()
    for item in data:
        if item["id"] == ticket_id:
            item["status"] = body.status
            save_db(data)
            return item
    raise HTTPException(status_code=404, detail="Заявка не найдена")

@app.get("/", response_class=HTMLResponse)
def index():
    return """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>ФиксПоинт — Учёт ремонтов</title>
    <style>
        body { font-family: system-ui, sans-serif; background: #f4f6f9; margin: 0; padding: 20px; color: #1e293b; }
        .container { max-width: 960px; margin: 0 auto; background: #fff; padding: 24px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); }
        h1 { margin-top: 0; color: #0f172a; display: flex; justify-content: space-between; align-items: center; }
        .badge-db { font-size: 13px; background: #e0f2fe; color: #0369a1; padding: 4px 10px; border-radius: 20px; }
        form { display: grid; grid-template-columns: 1fr 1fr 1fr 120px auto; gap: 10px; margin-bottom: 24px; background: #f8fafc; padding: 14px; border-radius: 8px; }
        input, select, button { padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 14px; }
        button { background: #2563eb; color: #fff; border: none; cursor: pointer; font-weight: 500; }
        button:hover { background: #1d4ed8; }
        .filters { margin-bottom: 14px; display: flex; gap: 10px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { text-align: left; padding: 12px; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
        th { background: #f8fafc; color: #475569; }
        .status-Принят { background: #fef3c7; color: #92400e; padding: 3px 8px; border-radius: 12px; font-weight: 500; }
        .status-В\\ работе { background: #dbeafe; color: #1e40af; padding: 3px 8px; border-radius: 12px; font-weight: 500; }
        .status-Готов { background: #dcfce7; color: #166534; padding: 3px 8px; border-radius: 12px; font-weight: 500; }
    </style>
</head>
<body>
<div class="container">
    <h1>Сервисный центр «ФиксПоинт» <span class="badge-db">БД: tickets.json</span></h1>
    <form id="addForm">
        <input type="text" id="device" placeholder="Устройство (напр. iPhone 14)" required>
        <input type="text" id="issue" placeholder="Неисправность" required>
        <input type="text" id="client" placeholder="Клиент (напр. Олег В.)" required>
        <input type="number" id="price" placeholder="Цена, ₽" required>
        <button type="submit">+ Принять</button>
    </form>
    <div class="filters">
        <input type="text" id="search" placeholder="Поиск по устройству или клиенту..." oninput="render()">
        <select id="statusFilter" onchange="render()">
            <option value="">Все статусы</option>
            <option value="Принят">Принят</option>
            <option value="В работе">В работе</option>
            <option value="Готов">Готов</option>
        </select>
    </div>
    <table>
        <thead>
            <tr><th>№</th><th>Устройство</th><th>Неисправность</th><th>Клиент</th><th>Цена</th><th>Статус</th><th>Сменить статус</th></tr>
        </thead>
        <tbody id="tbody"></tbody>
    </table>
</div>
<script>
    let tickets = [];
    async function load() {
        const res = await fetch('/api/tickets');
        tickets = await res.json();
        render();
    }
    function render() {
        const q = document.getElementById('search').value.toLowerCase();
        const st = document.getElementById('statusFilter').value;
        const filtered = tickets.filter(t =>
            (!st || t.status === st) &&
            (t.device.toLowerCase().includes(q) || t.client.toLowerCase().includes(q) || String(t.id).includes(q))
        );
        document.getElementById('tbody').innerHTML = filtered.map(t => `
            <tr>
                <td><b>#${t.id}</b></td>
                <td>${t.device}<br><small style="color:#64748b">${t.created}</small></td>
                <td>${t.issue}</td>
                <td>${t.client}</td>
                <td>${t.price} ₽</td>
                <td><span class="status-${t.status}">${t.status}</span></td>
                <td>
                    <select onchange="changeStatus(${t.id}, this.value)">
                        <option value="Принят" ${t.status==='Принят'?'selected':''}>Принят</option>
                        <option value="В работе" ${t.status==='В работе'?'selected':''}>В работе</option>
                        <option value="Готов" ${t.status==='Готов'?'selected':''}>Готов</option>
                    </select>
                </td>
            </tr>
        `).join('');
    }
    document.getElementById('addForm').onsubmit = async (e) => {
        e.preventDefault();
        await fetch('/api/tickets', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                device: document.getElementById('device').value,
                issue: document.getElementById('issue').value,
                client: document.getElementById('client').value,
                price: Number(document.getElementById('price').value)
            })
        });
        e.target.reset();
        load();
    };
    async function changeStatus(id, status) {
        await fetch(`/api/tickets/${id}`, {
            method: 'PATCH',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({status})
        });
        load();
    }
    load();
</script>
</body>
</html>
"""
