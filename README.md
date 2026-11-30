# MADINA AI

**MADINA AI** — Windows uchun ovoz va matn orqali boshqariladigan shaxsiy AI agent. JARVIS obrazidan ilhomlangan, ammo o'ziga xos nom, interfeys va funksiyalar bilan.

## Hozirgi imkoniyatlar
- [x] O'zbekcha Vosk modeli orqali offline nutqni tanish.\n- [x] HUD ichidagi matnli chat: yozish maydoni, yuborish tugmasi va suhbat tarixi.\n- [x] Ovozli va yozma xabarlar bitta Intent/Director yo'nalishidan o'tadi.
- [x] Cheklangan mikrofon navbati orqali kechikish/bufer to'lishini kamaytirish.
- [x] Futuristik HUD: animatsiyali markaziy orb, holat ranglari, ovoz to'lqini va tizim kartalari.
- [x] Ovozli buyruq bilan soat, sana, hafta kuni va kalendarni ko'rsatish.
- [x] Ovozli taymer: "besh daqiqalik taymer", "taymerni bekor qil".
- [x] "Madina, soat nechi?" kabi bir gapning o'zida uyg'onish va buyruqni qabul qilish.
- [x] Har bir foydalanuvchiga mo'ljallangan javobni ovozga uzatish.
- [x] Microsoft Edge TTS orqali o'zbekcha MadinaNeural ayol ovozi; internet bo'lmasa Windows SAPI zaxirasi.
- [x] Gemini asosiy AI va OpenRouter zaxira AI.
- [x] Telegram Desktopni ovoz bilan ochish.
- [x] Selenium orqali ko'rinadigan Chrome: sayt ochish, qidirish, sahifani o'qish, havolani ochish va maydonlarni to'ldirish.
- [x] Kontakt chatini foydalanuvchi tanlaganidan keyin, ovozli tasdiq bilan Telegram xabari yuborish.
- [ ] Dasturlar ichida murakkab real vazifalarni bajarish — keyingi bosqich.
- [ ] Windows tizimiga kirganda avtomatik ishga tushish — keyingi bosqich.

## O'rnatish
Python 3.11+ tavsiya qilinadi. Python 3.15 hamda Windows x64 uchun miniaudio tayyor wheel mavjud.

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
Copy-Item .env.example .env
python main.py
```

O'zbekcha Vosk modeli `models/vosk-model-small-uz-0.22` ichida bo'lishi kerak. Model GitHub'ga yuklanmaydi. `.env` ichiga Gemini va OpenRouter kalitlarini kiriting; haqiqiy kalitlarni GitHub'ga yubormang.

\n## Matnli va ovozli suhbat\n\nMADINA HUD pastidagi yozish maydoniga savol yoki buyruq yozib, **YUBORISH** tugmasini bosing yoki Enter tugmasidan foydalaning. Ovozli rejimda esa "Madina" uyg'onish so'zini ayting. Har ikki usul bir xil buyruq tahlili, suhbat oqimi va AI Director orqali ishlaydi; matn yozish uchun uyg'onish so'zi kerak emas. Javoblar HUD suhbat tarixida ko'rinadi va mavjud ovoz tizimi orqali ham aytiladi.\n\n## Ovoz va maxfiylik
Mikrofon tinglashi Vosk orqali lokal bajariladi; tanilgan audio serverga yuborilmaydi. Tabiiy o'zbekcha MadinaNeural ovozini yaratish uchun javob matni Microsoft Edge TTS xizmatiga yuboriladi va audio kompyuterda ijro etiladi. Internet bo'lmasa, mavjud Windows SAPI ovozi zaxira sifatida ishlatiladi. Maxfiy yoki shaxsiy matnlarni bulutli TTS orqali ovozlashni xohlamasangiz, internet TTS'ni o'chirib, faqat lokal ovozdan foydalaning.

## Telegram orqali xabar yuborish

1. "Madina, Telegramni och" deb ayting.
2. "Madina, Telegramga xabar yubor" deb ayting.
3. Kontakt ismini ayting, so'ng Telegramda aynan shu kontakt chatini o'zingiz ochib, "tayyor" deng.
4. Xabar matnini ayting. Madina matnni ovoz chiqarib qaytaradi.
5. Faqat "ha yubor" deganingizdan keyin, Telegram oynasi faol bo'lsa, xabar yuboriladi. "bekor" deb istalgan bosqichda to'xtatish mumkin.

Madina kontaktlar ro'yxatini avtomatik o'qimaydi; chatni foydalanuvchi tanlaydi. Xabar yuborish uchun `pyautogui`, `pyperclip` va `pygetwindow` paketlari `requirements.txt` orqali o'rnatiladi.

## Brauzerni ovoz bilan boshqarish

Selenium Chrome brauzerini ko'rinadigan oyna sifatida ishga tushiradi. Brauzer profili `data/browser_profile` ichida saqlanadi, shuning uchun saytlarga kirish sessiyalari keyingi ishga tushirishda saqlanishi mumkin. Brauzerda foydalanuvchining o'zi login qiladi.

Ovozli buyruqlar:
- "Madina, brauzerni och" — Google bilan brauzerni ishga tushiradi.
- "Madina, saytga kir example.com" — manzilni ochadi.
- "Madina, brauzerda qidir sun'iy intellekt" — Google'dan qidiradi.
- "Madina, sahifani o'qib ber" — joriy sahifa matnini oladi va AI orqali tushuntiradi.
- "Madina, havolani och Yangiliklar" — sahifadagi mos havolani ochadi.
- "Madina, brauzerda maydon Ism ga Faxriyor yoz" — mos maydonni to'ldiradi, lekin formani yubormaydi.

Madina hozircha parolni avtomatik kiritmaydi, formalarni yubormaydi, xarid/to'lov yoki akkaunt sozlamalarini tasdiqsiz bajarmaydi. Sahifadagi matn ishonchsiz tashqi kontent sifatida ko'riladi.

## GitHub boshqaruvi

Madinaga GitHub API orqali shaxsiy repozitoriylaringga ruxsat berish uchun GitHub'da **Fine-grained personal access token** yarat. Faqat kerakli repozitoriylarni tanla va quyidagi ruxsatlarni ber:

- Metadata: Read-only
- Contents: Read and write
- Pull requests: Read and write (PR yaratish uchun; hozirgi ovozli buyruqlar fayllarni o'qish/tahrirlashni bajaradi)

Tokenni hech qachon chatga yoki GitHub repozitoriyga yuborma. Uni faqat kompyuteringdagi `.env` faylining `MADINA_GITHUB_TOKEN=` qatoriga joyla. `.env` GitHub'ga yuklanmasligi kerak. Tokenni faqat Madina ishlaydigan lokal kompyuterda saqla.

Ovozli buyruqlar:
- "Madina, GitHub repolarim" — ruxsat berilgan repozitoriylarni sanaydi.
- "Madina, GitHub nabiev-zzz/MadinaAI ni och" — repozitoriyni brauzerda ochadi.
- "Madina, GitHub nabiev-zzz/MadinaAI haqida" — repo ma'lumotini aytadi.
- "Madina, GitHub nabiev-zzz/MadinaAI fayllarini ko'rsat" — fayl/papkalar tuzilmasini ko'rsatadi.
- "Madina, GitHub nabiev-zzz/MadinaAI fayl README.md ni och" — faylni o'qib, AI orqali tushuntiradi.
- "Madina, GitHub nabiev-zzz/MadinaAI fayl README.md ni o'zgartir matnni yangila" — AI tahrir loyihasini tayyorlaydi; faqat "ha githubga saqla" deganingdan keyin GitHub'ga commit qiladi. "bekor" hech narsani o'zgartirmasdan to'xtatadi.

Token faqat tanlangan repo va berilgan ruxsatlar doirasida ishlaydi. Repozitoriy o'chirish, account sozlamalari, billing va tashkilot administratorligi kabi xavfli yoki hisob darajasidagi amallar ushbu modulda ataylab yoqilmagan.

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
