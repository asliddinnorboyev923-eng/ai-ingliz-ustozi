# AI ingliz tili ustozi

Maktab o'quvchilari (4–11-sinf) uchun ingliz tili platformasi: video darslar, darsdagi
AI ustozga savol, mini testlar, speaking va writing mashqlari AI bahosi bilan, o'qituvchi
paneli, ota-onaga Telegram hisobot va Multilevel (CEFR) uslubidagi mock imtihon.

Hozirgi holat: **MVP to'liq yozilgan va kalitsiz ishlaydi.** Barcha AI xizmatlari "fake"
rejimda turadi: javoblar deterministik, pul sarflanmaydi. Haqiqiy kalitlar `.env` ga
qo'yilishi bilan o'sha xizmat yoqiladi, kodni o'zgartirish shart emas.

---

## Nima qurilgan

**O'quvchi (4–6-sinf, A guruh, va B/C guruhlar uchun namunalar)**
- Sinf kodi → ismini tanlash → 4 xonali PIN bilan kirish (yoki o'qituvchi QR kodi orqali).
- Video dars: video bo'lmasa slaydlar ko'rinadi; har bir sahna vaqti saqlanadi.
- "Ustozdan so'rash": video to'xtaydi, savol shu daqiqadagi sahna bilan birga yuboriladi.
- Mini test: javob, to'g'ri variant va o'zbekcha izoh; xato mavzular o'qituvchiga boradi.
- Speaking: 30 soniyagacha ovoz yozish → matnga aylantirish → baho, xatolar va xarakter izohi.
- Writing: matn → mezonlar bo'yicha baho, xato joylari belgilanadi, tuzatilgan variant.
- 4 ta ustoz xarakteri: hazilkash, qattiqqo'l, mehribon, sarguzashtchi. Baho hamma uchun bir xil
  hisoblanadi, faqat izoh ohangi o'zgaradi.
- Kunlik limitlar (speaking daqiqasi, writing soni, savollar soni) serverda nazorat qilinadi.
- Ota-ona roziligi bo'lmasa AI mashqlar yopiq.
- Mock imtihon (C guruh, 10–11-sinf): reading avtomatik, writing/speaking AI bahosi bilan.

**O'qituvchi**
- Sinflar ro'yxati, sinf bo'yicha zaif mavzular, faol emas o'quvchilar.
- O'quvchi kartasi: test, speaking, writing tarixi; AI bahosini qo'lda tuzatish; limitni oshirish;
  PIN'ni yangilash; ota-ona uchun Telegram havolasi.
- Sinf rejimi: proyektor uchun QR kod, dars tanlash va A/B dialog kartochkalari.
- Kirish kartochkalarini chop etish.
- Pilot ko'rsatkichlari: o'qituvchi va AI bahosi farqi, faollik, xarajat (so'mda).

**Maktab admini**: maktab bo'yicha umumiy ko'rinish, sinf yaratish va o'qituvchiga biriktirish.

**Ota-ona**: rozilik sahifasi (havola orqali), Telegram bot orqali haftalik hisobot
(har yakshanba 18:00, Toshkent vaqti).

**To'lov**: tariflar, 9 oyga oldindan to'lasa 1 oy bonus, hozircha sinov to'lov tizimi.

**Xavfsizlik va xarajat**
- Bolaning ismi, telefoni va maktabi AI xizmatlariga yuborilmaydi (yuborishdan oldin olib
  tashlanadi, javobda qayta tiklanadi).
- Har bir AI chaqiruvi narxi bilan yoziladi; kunlik chegaradan oshsa ogohlantirish.
- Kalitlar faqat muhit o'zgaruvchilarida; repoda hech qanday kalit yo'q.

**Yordamchi vositalar**
- `python manage.py persona_check` — 4 xarakter izohlarini tekshiradi.
- `python manage.py compare_models baholar.csv` — o'qituvchi bahosi bilan arzon va kuchli
  modelni solishtiradi (farq va so'mdagi narx).
- `spikes/stt/run.py` — 10 bola ovozida STT aniqligini (WER) o'lchaydi.
- `video/` — dars YAML faylidan Remotion orqali MP4 video yasash.

## Tuzilma

```
backend/    Django + DRF API, Celery, AI provayderlari, testlar
frontend/   Next.js sayt (o'quvchi, o'qituvchi, maktab, ota-ona, to'lov)
content/    Darslar, testlar, mavzular, rubrikalar, rozilik matni (YAML / Markdown)
video/      Remotion: darsni videoga aylantirish
spikes/stt/ STT sinovi skripti
deploy/     Docker uchun ishga tushirish skriptlari
```

Darslar `content/` dagi YAML fayllarda. Yangi dars qo'shish uchun `content/lessons/` ga fayl
qo'shing va `python manage.py load_content` ni ishga tushiring (Docker'da o'zi bajariladi).
Bitta YAML fayldan ham video, ham AI ustoz konteksti olinadi.

---

## Ishga tushirish

### 1-usul: Docker (eng oson)

Kerak: Docker va Docker Compose.

```bash
cp .env.example .env
docker compose up --build
```

- Sayt: http://localhost:3000
- API hujjati: http://localhost:8000/api/docs
- Admin panel: http://localhost:8000/admin

### 2-usul: Docker'siz (dasturchi uchun)

Kerak: Python 3.12, Node.js 22.

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export CELERY_TASK_ALWAYS_EAGER=true      # Redis'siz ishlash
python manage.py migrate
python manage.py seed_demo                # kontent + demo maktab
python manage.py runserver                # http://localhost:8000

# Frontend (boshqa terminalda)
cd frontend
npm install
npm run dev                               # http://localhost:3000
```

### Demo kirish ma'lumotlari

`SEED_DEMO=1` bo'lsa (yoki `seed_demo` ishga tushirilsa) yaratiladi:

| Kim | Qayerdan | Ma'lumot |
|---|---|---|
| O'qituvchi | /oqituvchi/kirish | +998900000001 / teacher123 |
| Maktab admini | /oqituvchi/kirish | +998900000002 / admin123 |
| O'quvchi | /kirish | sinf kodi DEMA5A, istalgan ism, PIN 1234 |

**Haqiqiy serverda `SEED_DEMO=0` qiling** — demo parollar hammaga ma'lum.

### Testlar

```bash
cd backend && pytest && ruff check .
cd frontend && npm run typecheck && npm test && npm run build
cd video && npm run typecheck && npm test
```

GitHub'da har bir push'da shu tekshiruvlar avtomatik ishlaydi (`.github/workflows/ci.yml`).

### Video yasash

```bash
cd video
npm install
npm run props -- a-01        # YAML → props/a-01.json
npm run studio               # brauzerda ko'rish va tahrirlash
npm run render -- a-01       # out/a-01.mp4 (birinchi marta Chrome yuklab olinadi)
```

Tayyor videoni fayl omboriga yuklab, dars YAML faylidagi `video_url` ga yozing.

---

## Haqiqiy xizmatlarni yoqish

Har biri mustaqil: faqat kerakli qatorlarni `.env` da o'zgartiring va qayta ishga tushiring.

| Xizmat | `.env` da |
|---|---|
| Baholash va AI ustoz (Claude) | `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY=...` |
| Nutqni matnga aylantirish | `STT_PROVIDER=openai`, `OPENAI_API_KEY=...` (`OPENAI_BASE_URL` bilan boshqa mos xizmat ham bo'ladi) |
| Ustoz ovozi (TTS) | `TTS_PROVIDER=openai_compatible`, `TTS_API_KEY`, `TTS_BASE_URL`, `TTS_MODEL`, ovoz nomlari |
| Telegram hisobot | `TELEGRAM_PROVIDER=bot_api`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME`, `TELEGRAM_WEBHOOK_SECRET` |
| Fayl ombori | `USE_S3=true` va `S3_*` qatorlari |

Telegram webhook manzili: `https://<domen>/api/telegram/webhook/<TELEGRAM_WEBHOOK_SECRET>`.

`/api/health` qaysi provayder yoqilganini ko'rsatadi.

Production uchun qo'shimcha: `DJANGO_DEBUG=false`, uzun tasodifiy `DJANGO_SECRET_KEY`,
`DJANGO_ALLOWED_HOSTS` va `CORS_ALLOWED_ORIGINS` ga o'z domeningiz, `POSTGRES_PASSWORD`
ni o'zgartiring, oldiga HTTPS beradigan proxy (masalan Caddy yoki nginx) qo'ying.

---

## Sizdan kerak bo'ladiganlar

Kod tayyor. Quyidagilar faqat sizda bo'lishi mumkin. Ular kelguncha tizim fake rejimda ishlaydi.

**Kalitlar va hisoblar** (`.env` ga qo'yiladi, menga chatda yubormang — serverga o'zingiz qo'yasiz
yoki xavfsiz yo'l bilan berasiz):
1. Anthropic API kaliti — baholash, izohlar, AI ustoz.
2. OpenAI (yoki mos) API kaliti — speaking uchun nutqni matnga aylantirish.
3. TTS xizmati: qaysi provayder, uning kaliti, model nomi va 4 xarakter uchun ovozlar.
4. HeyGen hisobi yoki tayyor avatar videolari — dars kirish qismi uchun.
5. Telegram bot tokeni va bot nomi (@BotFather orqali yaratiladi).

**Qarorlar**
6. Server: O'zbekistondagi hosting (bolalar ma'lumoti mahalliy saqlanishi talabi) va domen.
7. To'lov tizimi: Click, Payme yoki Uzum — tanlangach ulanadi.
8. Darslarni kim olib boradi (video uchun o'qituvchi yoki avatar) va birinchi mavzular ro'yxati.

**Tekshiruvlar**
9. Ota-ona roziligi matni (`content/consent/draft-v1.md`) — huquqshunos ko'rib chiqishi kerak.
10. 10 nafar bolaning ovoz yozuvi (rozilik bilan) — STT aniqligini o'lchash uchun.
11. Writing/speaking rubrikalari (`content/exams/rubrics.yaml`) rasmiy Multilevel mezonlari bilan
    solishtirilishi kerak.
12. Pilot: o'qituvchi 30–50 ta ishni o'zi baholasa, `compare_models` bilan qaysi model
    yetarliligini aniqlaymiz.
