# Uy sharoitidagi AI aqlli kamera — amaliy roadmap

## Maqsad

Ushbu loyiha bitta video yoki kamera oqimidan odamlarni aniqlaydi, ularni vaqtinchalik kuzatadi, ustki kiyim rangini taxmin qiladi, natijani lokal SQLite bazaga yozadi va quyidagiga o‘xshash so‘rovga javob beradi:

> Oxirgi bir soatda qizil kiyimli odamni ko‘rsat.

Javob mos vaqt oralig‘i va videodan kesilgan qisqa MP4 parchalari bo‘ladi. Bu bepul yoki juda arzon, bitta kamera uchun uy prototipi; yuz yoki shaxsni aniqlash tizimi emas.

## Real kutilma

Qurilma: Acer Aspire 3, Intel Core i5, 8 GB RAM, 128 GB SSD, 1 TB HDD, Kubuntu.

| Vazifa | Holat |
|---|---|
| MP4 tahlili, bitta 720p manba | Ha |
| YOLO modelini GPU’da ishlatish | Ha, tezroq |
| Person detection va tracking | Ha |
| Ustki kiyim rangini taxmin qilish | Ha |
| SQLite qidiruvi va clip kesish | Ha |
| Bir nechta 1080p kamera real-time | Tavsiya etilmaydi |
| Modelni noldan o‘qitish | Amaliy emas |
| Odamni turli kamerada aniq tanish | MVP doirasida emas |

Birinchi maqsad real-time FPS emas. Maqsad — video uchun ishonchli indeks yaratish. 10 daqiqalik videoni 20–40 daqiqada tahlil qilish ham dastlab normal.

## MVP ta’rifi

MVP quyidagi zanjir ishlaganda tayyor hisoblanadi:

~~~
MP4 video
  → har 3–5-kadrda person detection
  → ByteTrack bilan track ID
  → yuqori tana qismidan dominant rang
  → SQLite event indeksi
  → rang + vaqt so‘rovi
  → matching MP4 clip
~~~

Qabul mezoni: uy ichidagi 5–10 daqiqalik testlarda qizil, ko‘k va qora ustki kiyimli odamlar uchun kutilgan holatlarning kamida 80 foizi clip orqali topiladi. Har natijani clipni ochib tekshirish kerak.

## Arxitektura

~~~
MP4 / USB webcam / IP kamera
          │
          ▼
   OpenCV video reader
          │
          ▼
YOLO: faqat person detection
          │
          ▼
ByteTrack: vaqtinchalik track ID
          │
          ▼
upper-body crop → HSV dominant color
          │
          ├──► annotatsiyali preview video
          ▼
 SQLite event index
(video, vaqt, rang, track, confidence)
          │
          ▼
qidiruv parseri → FFmpeg clip extractor
~~~

Muhim prinsip: qidiruvda videoni qayta AI tahlil qilmang. Bir marta indekslang, keyin SQLite’dan tez qidiring.

## Jihozlar

Hozir boshlash uchun:

- Mavjud laptop.
- Telefon bilan olingan 720p MP4 test videolar.
- 1 TB HDD’da 15–30 GB bo‘sh joy.
- Paketlarni bir marta yuklab olish uchun internet.

Keyingi, ixtiyoriy jihozlar:

- 720p USB webcam yoki eski Android telefonni lokal IP kamera qilish.
- Laptop sovutish stendi.
- 16 GB RAM — eng foydali upgrade.
- Mavjud NVIDIA GeForce MX330 GPU'dan hisoblashda to'liq foydalanish.

Kamera sotib olishdan oldin asosiy pipeline’ni MP4 bilan isbotlang.

## Dasturiy stack

| Vazifa | Vosita |
|---|---|
| Video o‘qish, preview | OpenCV |
| Person detection/tracking | Ultralytics YOLO + ByteTrack |
| Hisoblash | PyTorch (CUDA/GPU) |
| Kiyim rangi | OpenCV HSV |
| Hodisalar indeksi | SQLite |
| Clip kesish | FFmpeg |
| Uzbek/English so‘rov parseri | Python qoidalari va regex |
| Test | pytest |

MVP uchun LLM kerak emas. Qoidali parser rang va oddiy vaqt iboralarini tushunsa yetarli.

## Maxfiylik va disk

- Kod va virtual muhitni SSD’da, original video va cliplarni HDD’da saqlang.
- Faqat o‘zingizning yoki rozilik bilan olingan videodan foydalaning.
- Kamera shaxsiy joylarga qaratilmasin.
- Video va bazani ommaviy bulutga yuklamang.
- Avtomatik o‘chirishni keyin qo‘shing; avval videolarni qo‘lda nazorat qiling.

## Papkalar

~~~
~/smart-camera/
├── .venv/
├── requirements.txt
├── config.yaml
├── data/
│   ├── input/
│   ├── db/events.sqlite3
│   ├── previews/
│   └── clips/
├── models/
├── src/
│   ├── ingest.py
│   ├── detect_track.py
│   ├── color.py
│   ├── database.py
│   ├── index_video.py
│   ├── query.py
│   └── clips.py
├── scripts/
└── tests/
~~~

Katta MP4 fayllarni HDD’da ushlang; data/input uchun symlink yoki config yo‘lidan foydalanish mumkin.

## Phase 0 — Muhitni tayyorlash

Maqsad: Python, OpenCV, YOLO va FFmpeg ishlashi.

~~~bash
sudo apt update
sudo apt install -y python3-venv python3-pip ffmpeg libgl1 libglib2.0-0 sqlite3
mkdir -p ~/smart-camera/{data/input,data/db,data/previews,data/clips,src,scripts,tests,models}
cd ~/smart-camera
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
~~~

Requirements:

~~~text
ultralytics
opencv-python
numpy
PyYAML
rich
pytest
~~~

~~~bash
pip install -r requirements.txt
python -c "import cv2, torch; print('OpenCV:', cv2.__version__); print('Torch:', torch.__version__)"
ffmpeg -version
~~~

Tayyorlik mezoni: tekshiruvlar xatosiz ishlaydi. YOLO birinchi ishlashda modelni yuklab olishi mumkin.

## Phase 1 — MP4 reader

Maqsad: video metadata va frame sampling.

Ingest moduli:

1. cv2.VideoCapture bilan videoni ochsin.
2. FPS, frame count, resolution va durationni chiqarsin.
3. Har N-kadrni iterator orqali bersin.
4. Video ochilmasa aniq xato bersin.
5. Barcha frame’larni RAM’da saqlamasin.

Telefon bilan 1–3 daqiqalik video yozing: qizil, ko‘k va qora ustki kiyimda odam ko‘rinsin.

~~~bash
python src/ingest.py --input data/input/test_01.mp4 --sample-every 10
~~~

Tayyorlik mezoni: video oxirigacha o‘qiladi, metadata to‘g‘ri, RAM oshib ketmaydi.

## Phase 2 — Person detection

Maqsad: tanlangan kadrlarda odamni topish va preview yaratish.

Boshlang‘ich model Ultralytics’ning nano COCO detection modeli bo‘lsin: yolo11n.pt yoki o‘rnatilgan versiyaga mos nano model. Faqat person klassini qidiring, ya’ni classes=[0].

Tavsiya parametrlar:

- imgsz=416;
- frame-stride=4;
- confidence threshold=0.40;
- 720p video.

~~~bash
python src/detect_track.py   --input data/input/test_01.mp4   --model yolo11n.pt   --classes person   --imgsz 416   --frame-stride 4   --preview data/previews/test_01_detected.mp4
~~~

Tayyorlik mezoni: preview’da person bounding box va confidence ko‘rinadi; bo‘sh xonada event yo‘q.

## Phase 3 — Tracking

Maqsad: bitta odam ketma-ket kadrlarda bir xil track ID olishi.

Ultralytics tracking rejimida ByteTrack ishlating:

~~~bash
python src/detect_track.py   --input data/input/test_01.mp4   --track --tracker bytetrack.yaml   --imgsz 416 --frame-stride 4
~~~

Vaqt hisoblash:

~~~text
timestamp_seconds = frame_index / source_fps
~~~

Har kuzatuv uchun track ID, timestamp, bbox va detection confidence saqlanadi.

Tayyorlik mezoni: odam kamera oldida yurganda ID ko‘pincha bir xil qoladi. Odam kadrdan chiqib qaytsa yangi ID olishi mumkin; bu normal va shaxsni tanish emas.

## Phase 4 — Kiyim rangi

Maqsad: person bounding box’dan ustki kiyim dominant rangini taxmin qilish.

Algoritm:

1. Person bounding box’ni crop qiling.
2. Crop markazining yuqori tana qismini oling: y=20–55 foiz, x=25–75 foiz.
3. HSV formatga aylantiring.
4. Juda qorong‘i pikselni black, saturation past pikselni white/gray ehtimoli sifatida tekshiring.
5. Qolgan hue qiymatlaridan dominant rang labelini bering.
6. Bir kadrga ishonmang: 1–2 soniyalik track oynasida majority vote ishlating.

Boshlang‘ich label’lar: red, orange, yellow, green, blue, purple, black, white, gray, unknown.

Qoidalar:

- color_confidence 0.55 dan past bo‘lsa unknown.
- Juda qisqa va beqaror rang natijalarini indekslamang.
- Yuz, qo‘l, sumka va fon xatoga sabab bo‘ladi; crop markazini saqlang.

Tayyorlik mezoni: yaxshi yorug‘likda qizil/ko‘k/qora ko‘pchilik holatda to‘g‘ri; noaniq holat unknown.

## Phase 5 — SQLite event indeksi

Maqsad: kadrlarni emas, qidiriladigan segmentlarni saqlash.

~~~sql
CREATE TABLE videos (
  id INTEGER PRIMARY KEY,
  path TEXT NOT NULL UNIQUE,
  recorded_at TEXT,
  duration_seconds REAL,
  fps REAL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE events (
  id INTEGER PRIMARY KEY,
  video_id INTEGER NOT NULL REFERENCES videos(id),
  track_id INTEGER,
  start_second REAL NOT NULL,
  end_second REAL NOT NULL,
  color TEXT NOT NULL,
  color_confidence REAL,
  detection_confidence REAL,
  sample_frame INTEGER,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_events_search
ON events(video_id, color, start_second, end_second);
~~~

Masalan, odam 32.4–46.8 soniya qizil ko‘rinsa, bitta event yarating. Real video vaqti recorded_at + start_second orqali hisoblanadi.

~~~bash
python src/index_video.py   --input data/input/test_01.mp4   --recorded-at '2026-08-12T18:00:00+05:00'
sqlite3 data/db/events.sqlite3 "SELECT color, start_second, end_second FROM events;"
~~~

Tayyorlik mezoni: eventlar segment sifatida saqlangan va SQL orqali ko‘rinadi.

## Phase 6 — Vaqt va tabiiy til qidiruvi

Maqsad: so‘rovdan rang va vaqt oralig‘ini ajratib, SQLite’dan eventlarni topish.

Minimal qo‘llab-quvvatlash:

- qizil kiyimli odamlarni ko'rsat
- red person last 60 minutes
- oxirgi 1 soatda qizil odam
- bugun 14:00 dan keyin ko'k kiyimli odam
- 2026-08-12 18:00 dan 19:00 gacha qora kiyimli odam

Normalize qoidalari:

~~~text
qizil/red → red
ko‘k/kok/blue → blue
qora/black → black
oq/white → white
yashil/green → green
~~~

~~~bash
python src/query.py --db data/db/events.sqlite3   --query "oxirgi 1 soatda qizil kiyimli odamlarni ko'rsat"
~~~

Natija video path, boshi/oxiri, real vaqt va confidence’ni jadval yoki JSON’da bersin. Parser rang yoki vaqtni tushunmasa, taxmin qilmasin — aniq xato chiqarsin.

Tayyorlik mezoni: qizil segment qaytadi, vaqt oralig‘idan tashqaridagi eventlar qaytmaydi.

## Phase 7 — Matching clip kesish

Maqsad: topilgan eventdan ko‘rish mumkin bo‘lgan MP4 yasash.

Har event uchun pre-roll=5 va post-roll=5 soniya qo‘shing. Chegaralarni video duration ichida ushlang.

~~~bash
python src/clips.py   --db data/db/events.sqlite3   --query "oxirgi 1 soatda qizil kiyimli odam"   --pre-roll 5 --post-roll 5   --output-dir data/clips
~~~

Tez kesish:

~~~bash
ffmpeg -ss 27.4 -to 51.8 -i input.mp4 -c copy output.mp4
~~~

Bu keyframe sabab boshlanishni ozgina siljitishi mumkin. Aniqroq kesish, sekinroq:

~~~bash
ffmpeg -ss 27.4 -to 51.8 -i input.mp4   -c:v libx264 -crf 23 -preset veryfast -c:a aac output.mp4
~~~

Tayyorlik mezoni: har qidiruv eventiga output clip yaratiladi va kerakli odam clip ichida ko‘rinadi.

## Phase 8 — Lokal kamera oqimi

Maqsad: MP4 pipeline’ni USB webcam yoki IP kamera bilan ishlatish.

~~~bash
ls /dev/video*
sudo apt install -y v4l-utils
v4l2-ctl --list-devices
~~~

Ishlash tartibi:

1. FFmpeg yoki OpenCV kamera oqimini 5–10 daqiqalik segmentlarga yozadi.
2. Segment yopilgach, alohida indekslash jarayoni uni tahlil qiladi.
3. Original segment va SQLite indeks HDD’da qoladi.
4. Qidiruv tayyor segmentlarda ishlaydi.

Dastlab yozish va og‘ir AI tahlilni bitta jarayonda aralashtirmang.

Tayyorlik mezoni: 10 daqiqalik yozuv diskka tushadi, indekslanadi va rang bo‘yicha clip qaytaradi.

## GPU (CUDA) va 8 GB RAM optimizatsiyasi

1. Nano modeldan foydalaning.
2. Faqat person klassini qoldiring.
3. imgsz 640 emas, 416 yoki 320 bo‘lsin.
4. Har 4–8 kadrni tahlil qiling.
5. 720p inputdan boshlang.
6. Preview yozishni ixtiyoriy qiling.
7. Frame’larni stream qilib ishlang; hammasini listga yuklamang.
8. Tahlil paytida brauzer/IDE kabi og‘ir ilovalarni yoping.
9. Kod va virtual muhit SSD’da, videolar HDD’da bo‘lsin.
10. Temperatura oshsa frame stride’ni oshiring.

Tezlikni o‘lchang:

~~~text
processing_speed = video_duration_seconds / wall_clock_seconds
~~~

0.5x ko‘rsatkich 10 daqiqalik video 20 daqiqada indekslanishini anglatadi.

## Test ssenariylari

| Video | Ssenariy | Kutilgan natija |
|---|---|---|
| test_red.mp4 | qizil kiyim 00:10–00:25 | red event va clip |
| test_blue.mp4 | ko‘k kiyim 00:30–00:45 | blue event |
| test_empty.mp4 | bo‘sh xona | event yo‘q |
| test_two_people.mp4 | ikki odam, turli rang | ikki event |
| test_light_change.mp4 | yorug‘lik o‘zgaradi | crash bo‘lmasin; unknown mumkin |
| test_reentry.mp4 | odam chiqib qaytadi | ikki ID mumkin, ikkisi ham qidiriladi |

Har test uchun haqiqiy ko‘ringan vaqtni yozib boring. Qidiruv natijasini clipni ochib tekshiring.

## Milestone’lar

| Milestone | Natija |
|---|---|
| M0 | Muhit: OpenCV, YOLO, FFmpeg ishlaydi |
| M1 | MP4 metadata va frame sampling |
| M2 | Person detection preview |
| M3 | Track ID |
| M4 | Kiyim rang labeli |
| M5 | SQLite event index |
| M6 | Rang + vaqt qidiruvi |
| M7 | Matching cliplar |
| M8 | Live kamera, ixtiyoriy |

Har bosqichdan keyin Git commit qiling:

~~~bash
git init
git add .
git commit -m "M1: read MP4 metadata and frames"
~~~

Git ignore:

~~~text
.venv/
__pycache__/
data/input/
data/previews/
data/clips/
data/db/*.sqlite3
*.pt
~~~

## Troubleshooting

### Import yoki noto‘g‘ri Python

~~~bash
cd ~/smart-camera
source .venv/bin/activate
which python
pip show ultralytics
~~~

### OpenCV libGL xatosi

~~~bash
sudo apt install -y libgl1 libglib2.0-0
~~~

opencv-python va opencv-python-headless’ni birga o‘rnatmang; bittasini tanlang.

### YOLO sekin

- imgsz’ni 320 ga tushiring.
- frame-stride’ni 6 yoki 8 qiling.
- 720p ishlating.
- Nano model va faqat person klassi bilan ishlang.

### RAM tugaydi

- Barcha kadrlarni listda saqlamang.
- Previewni o‘chiring.
- Boshqa og‘ir dasturlarni yoping.
- free -h bilan RAM/swap’ni tekshiring.

### Rang xato

- Upper-torso crop’ni toraytiring.
- HSV saturation/value thresholdlarini test videolaringiz bilan sozlang.
- Low-confidence’ni unknown qiling.
- Track bo‘yicha majority vote ishlating.
- Xonani yaxshiroq yoritib test qiling.

### Track ID almashadi

Bu normal cheklov. Stride’ni juda katta qilmang, kamera joyini barqaror tuting va confidence threshold’ni haddan tashqari baland qo‘ymang.

### Clip chegarasi noto‘g‘ri

-c copy tez, biroq keyframe bilan cheklanadi. Aniq boshlanish kerak bo‘lsa FFmpeg re-encode buyruğidan foydalaning.

## Bir haftalik reja

| Kun | Ish | Natija |
|---|---|---|
| 1 | Phase 0–1 | Muhit va MP4 reader |
| 2 | Phase 2 | Detection preview |
| 3 | Phase 3 | Tracking |
| 4 | Phase 4 | Basic color |
| 5 | Phase 5 | SQLite index |
| 6 | Phase 6–7 | Qidiruv va clip |
| 7 | Test va parametr tuning | Ishlaydigan MVP |

## Keyingi upgrade’lar

MVP ishonchli ishlagach:

1. Streamlit yoki Flask’da oddiy qidiruv oynasi.
2. 5–10 minutlik avtomatik recording segmentlari.
3. Eshik yoki yo‘lak uchun zone/ROI.
4. Masalan, 7 kundan eski videoni xavfsiz tozalash siyosati.
5. 16 GB RAM.
6. Kattaroq va kuchliroq GPU bilan real-time yoki ko‘p kamera.
7. Erkin Uzbek so‘rovlar uchun local LLM/API; maxfiylik va xarajatni avval baholang.

## Boshlash tartibi

1. Phase 0 buyruqlarini bajaring.
2. Qizil, ko‘k va qora ustki kiyimli uchta qisqa MP4 yozing.
3. Avval reader, keyin detection, so‘ng trackingni ishlating.
4. Preview’ni har bosqichda qo‘lda tekshiring.
5. Color, SQLite, search va clipni ketma-ket qo‘shing.
6. Faqat zanjir barqaror ishlagach live kameraga o‘ting.

Eng muhim qoida: bir vaqtning o‘zida hamma funksiyani yozmang. Har kichik bosqichni test qilib, ishlayotganini ko‘ring, keyin keyingisini qo‘shing.

