# MADINA AI

**MADINA AI** — Windows uchun ovoz orqali boshqariladigan shaxsiy yordamchi. JARVIS obrazidan ilhomlangan, ammo o'ziga xos nom, interfeys va funksiyalar bilan.

## Hozirgi imkoniyatlar
- [x] O'zbekcha Vosk modeli orqali offline nutqni tanish.
- [x] Cheklangan mikrofon navbati orqali kechikish/bufer to'lishini kamaytirish.
- [x] Futuristik HUD: animatsiyali markaziy orb, holat ranglari, ovoz to'lqini va tizim kartalari.
- [x] Ovozli buyruq bilan soat, sana, hafta kuni va kalendarni ko'rsatish.
- [x] Ovozli taymer: "besh daqiqalik taymer", "taymerni bekor qil".
- [x] "Madina, soat nechi?" kabi bir gapning o'zida uyg'onish va buyruqni qabul qilish.
- [x] Matn kiritish maydoni yo'q; interfeys ovoz uchun mo'ljallangan.
- [ ] Dasturlar ichida real vazifalarni bajarish — keyingi bosqich.
- [ ] Windows tizimiga kirganda avtomatik ishga tushish — keyingi bosqich.
- [ ] O'zbekcha tabiiy ayol ovozi — hozirgi kompyuterdagi SAPI ovozlariga bog'liq.

## O'rnatish
Python 3.11+ tavsiya qilinadi.

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

O'zbekcha Vosk modeli `models/vosk-model-small-uz-0.22` ichida bo'lishi kerak. Model GitHub'ga yuklanmaydi.

## Ovozli buyruqlar
- "Madina, soat nechi?" — jonli soat paneli.
- "Madina, bugun sana" — sana va hafta kuni.
- "Madina, kalendarni ko'rsat" — joriy oy.
- "Madina, besh daqiqalik taymer" — taymer.
- "Madina, taymerni bekor qil" — taymerni bekor qilish.
- "Madina, oynani yop" — qo'shimcha panelni yashirish.
- "Madina, to'xta" — tinglashni yakunlash.

## Xavfsizlik va maxfiylik
Mikrofon tinglashi Vosk orqali lokal bajariladi; audio yozib olinmaydi yoki serverga yuborilmaydi. Hozircha fayllarni o'chirish, xabar yuborish, xarid va deploy kabi xavfli amallar mavjud emas. Bunday imkoniyatlar qo'shilganda alohida ovozli tasdiq talab qilinadi.
