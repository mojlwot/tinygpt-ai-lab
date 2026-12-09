# TinyGPT AI Lab (MacBook Local Dev + Jetson Orin Nano)

โปรเจกต์เริ่มต้นสำหรับทำแล็บ **TinyGPT AI Lab** บน MacBook ก่อนเชื่อมต่อกับบอร์ด Jetson Orin Nano

## โครงสร้างโปรเจกต์
- `backend/` — FastAPI + Ollama Streaming API (SSE) + CORS (รองรับ Set 2 Lab 2, 3, 5 และจำลอง API สำหรับ Set 3)
- `frontend/` — Next.js (App Router) + Tailwind CSS Chat UI

## วิธีรันบน MacBook

### 1. รัน Backend (FastAPI)
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```
- ทดสอบ Swagger UI: http://127.0.0.1:8000/docs

### 2. รัน Frontend (Next.js)
```bash
cd frontend
npm run dev
```
- เปิดหน้าเว็บ: http://localhost:3000

### 3. เมื่อย้ายไปใช้กับ Jetson Orin Nano
- คัดลอก `backend/.env.example` เป็น `backend/.env` แล้วแก้ `OLLAMA_HOST=http://<IP-ของ-Jetson>:11434`
- หรือย้ายโฟลเดอร์ `backend/` ไปรันบน Jetson แล้วรัน `frontend/` บน MacBook
