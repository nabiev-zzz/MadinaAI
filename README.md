# MADINA AI

**MADINA AI** — Windows uchun ovoz orqali boshqariladigan shaxsiy yordamchi. Asosiy muloqot o'zbek tilida, klaviaturada yozish shart emas.

## Hozirgi imkoniyatlar
- [x] O'zbekcha Vosk modeli orqali offline nutqni tanish.
- [x] Mikrofon audio navbatini cheklash orqali kechikish/bufer to'lishini kamaytirish.
- [x] Futuristik qoramtir oynada animatsiyali Madina orb'i.
- [x] "Madina, soat nechi?" — ekranda jonli soat paneli va ovozli javob.
- [x] "Madina, kalendarni ko'rsat" — joriy oy kalendari.
- [x] "Madina, oynani yop" — qo'shimcha panelni yashirish.
- [x] Matn kiritish maydoni yo'q; boshqaruv ovoz orqali.
- [ ] Dasturlar ichida amaliy ish bajarish — keyingi bosqichlarda xavfsiz ruxsatlar bilan.
- [ ] Windows tizimiga kirganda avtomatik ishga tushish — alohida sozlash bosqichi.

## Ishga tushirish
Python 3.11+ tavsiya qilinadi.

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

O'zbekcha Vosk modeli `models/vosk-model-small-uz-0.22` papkasida bo'lishi kerak. Model papkasi GitHub'ga yuklanmaydi.

## Ovozli buyruqlar
- "Madina" — yordamchini uyg'otish.
- "Soat nechi?" — soat panelini ko'rsatish.
- "Kalendarni ko'rsat" — joriy oy kalendarini ko'rsatish.
- "Oynani yop" — soat/kalendar panelini yashirish.
- "To'xta" — yordamchini to'xtatish.

## Maxfiylik va xavfsizlik
Mikrofon tinglashi Vosk orqali lokal bajariladi; audio yozib olinmaydi yoki serverga yuborilmaydi. Hozircha fayllarni o'chirish, xabar yuborish, xarid va deploy kabi xavfli amallar mavjud emas. Bunday imkoniyatlar qo'shilganda alohida ovozli tasdiq talab qilinadi.
