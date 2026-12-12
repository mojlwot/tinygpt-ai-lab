# 02: สรุปการเชื่อมต่อ Jetson, ล้างไฟล์เก่า และตั้งค่า Backend

**วันที่อัปเดต:** 12 ธันวาคม 2026

---

## 1. สิ่งที่ทำไปในรอบนี้
1. **ตั้งค่าทางลัด SSH บน MacBook (`~/.ssh/config`):**
   * เพิ่มชื่อย่อ `jetson` ชี้ไปที่ `jetson01@100.101.84.22` (IP ของ Tailscale)
   * ส่ง SSH Key จาก MacBook ไปเก็บไว้บน Jetson แล้ว ทำให้พิมพ์แค่ `ssh jetson` ก็เข้าเครื่องได้ทันทีโดยไม่ต้องกรอกรหัสผ่าน
2. **ตรวจสอบและแก้ไขปัญหาการเชื่อมต่อผ่านสาย USB-C (`screen`):**
   * พบว่าช่วงที่ Jetson ออฟไลน์ เป็นเพราะ Wi-Fi บนบอร์ดหลุดการเชื่อมต่อ (`wlP1p1s0: disconnected`)
   * เมื่อต่อ Wi-Fi `MANA5G` กลับมา Tailscale ก็กลับมาออนไลน์ที่ IP `100.101.84.22` ตามเดิม
3. **ล้างโปรเจกต์เก่าบน Jetson:**
   * ลบโฟลเดอร์ `~/voice-demo` และไฟล์ติดตั้ง `.deb` ใน `~/Downloads` ออกแล้ว (เพิ่มพื้นที่ว่างเป็น `177G`)
   * เก็บ **Docker `open-webui`** และ **โมเดล Ollama** (`scb10x/typhoon2.5-qwen3-4b:latest`, `qwen3.5:4b`) ไว้สำหรับทำแล็บต่อ
4. **ติดตั้ง Backend บน Jetson (`/home/jetson01/tinygpt-ai-lab`):**
   * ดึงโค้ดจาก GitHub ลงบน Jetson
   * สร้าง `venv` (Python 3.12.3) และติดตั้งไลบรารีจาก `requirements.txt`
   * สร้างไฟล์ `.env` ตั้งค่าให้เชื่อมกับ Ollama บน Jetson และใช้โมเดล `scb10x/typhoon2.5-qwen3-4b:latest`

---

## 2. วิธีเปิดใช้งานในครั้งถัดไป
1. **เปิด Terminal บน MacBook แล้วสั่งรัน Backend บน Jetson:**
   ```bash
   ssh jetson "cd ~/tinygpt-ai-lab/backend && ./venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000"
   ```
2. **เปิด Terminal อีกแท็บ (หรือใช้ตัวที่เปิดอยู่) รันหน้าเว็บ Frontend บน MacBook:**
   ```bash
   cd ~/Downloads/tinygpt-ai-lab/frontend
   npm run dev
   ```
3. **เปิดเบราว์เซอร์ไปที่ `http://localhost:3000`**
   * ช่อง **Backend API URL** ด้านซ้าย ใส่: `http://100.101.84.22:8000`
   * พิมพ์ข้อความทดสอบได้เลยครับ
