# MADINA AI

**MADINA AI** — Windows uchun ovoz orqali boshqariladigan shaxsiy yordamchi. JARVIS obrazidan ilhomlangan, ammo o'ziga xos nom, interfeys va funksiyalar bilan.

## Hozirgi imkoniyatlar
- [x] O'zbekcha Vosk modeli orqali offline nutqni tanish.
- [x] Cheklangan mikrofon navbati orqali kechikish/bufer to'lishini kamaytirish.
- [x] Futuristik HUD: animatsiyali markaziy orb, holat ranglari, ovoz to'lqini va tizim kartalari.
- [x] Ovozli buyruq bilan soat, sana, hafta kuni va kalendarni ko'rsatish.
- [x] Ovozli taymer: "besh daqiqalik taymer", "taymerni bekor qil".
- [x] "Madina, soat nechi?" kabi bir gapning o'zida uyg'onish va buyruqni qabul qilish.
- [x] Har bir foydalanuvchiga mo'ljallangan javobni ovozga uzatish.
- [x] Microsoft Edge TTS orqali o'zbekcha MadinaNeural ayol ovozi; internet bo'lmasa Windows SAPI zaxirasi.
- [x] Gemini asosiy AI va OpenRouter zaxira AI.
- [ ] Dasturlar ichida murakkab real vazifalarni bajarish — keyingi bosqich.
- [ ] Windows tizimiga kirganda avtomatik ishga tushish — keyingi bosqich.

## O'rnatish
Python 3.11+ tavsiya qilinadi. Python 3.15 hamda Windows x64 uchun miniaudio tayyor wheel mavjud.

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python main.py
```

O'zbekcha Vosk modeli `models/vosk-model-small-uz-0.22` ichida bo'lishi kerak. Model GitHub'ga yuklanmaydi. `.env` ichiga Gemini va OpenRouter kalitlarini kiriting; haqiqiy kalitlarni GitHub'ga yubormang.

## Ovoz va maxfiylik
Mikrofon tinglashi Vosk orqali lokal bajariladi; tanilgan audio serverga yuborilmaydi. Tabiiy o'zbekcha MadinaNeural ovozini yaratish uchun javob matni Microsoft Edge TTS xizmatiga yuboriladi va audio kompyuterda ijro etiladi. Internet bo'lmasa, mavjud Windows SAPI ovozi zaxira sifatida ishlatiladi. Maxfiy yoki shaxsiy matnlarni bulutli TTS orqali ovozlashni xohlamasangiz, internet TTS'ni o'chirib, faqat lokal ovozdan foydalaning.

## Ovozli buyruqlar
- "Madina, soat nechi?" — jonli soat paneli.
- "Madina, bugun sana" — sana va hafta kuni.
- "Madina, kalendarni ko'rsat" — joriy oy.
- "Madina, besh daqiqalik taymer" — taymer.
- "Madina, taymerni bekor qil" — taymerni bekor qilish.
- "Madina, oynani yop" — qo'shimcha panelni yashirish.
- "Madina, to'xta" — tinglashni yakunlash.

## Xavfsizlik
Fayllarni o'chirish, xabar yuborish, xarid va production deploy kabi xavfli amallar qo'shilganda alohida ovozli tasdiq talab qilinadi.
