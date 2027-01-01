<div align="center">

<img src="assets/icon.png" alt="آیکون Pinglish" width="96">

# Pinglish

[English](README.md) | **فارسی** | [Deutsch](README.de.md)

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB)
![UI](https://img.shields.io/badge/UI-Flet%200.85-02569B)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

<div dir="rtl">

**فارسی را با حروف لاتین تایپ کنید یا فقط آن را بگویید، و متن درست فارسی بگیرید.**

یک برنامهٔ دسکتاپ ویندوز که پینگلیش / فینگلیش (`?salam chetori`) را هنگام تایپ
به فارسی (`سلام چطوری؟`) تبدیل می‌کند، اجازه می‌دهد هر کلمه را از فهرست
املاهای جایگزین اصلاح کنید، و گفتار فارسی را به‌صورت زنده به متن تبدیل می‌کند.

---

<a id="download"></a>
## دانلود

<a href="https://apps.microsoft.com/detail/9PLPN1KMX104"><img src="https://get.microsoft.com/images/en-us%20dark.svg" alt="Get it from Microsoft" width="200"></a>

**پیشنهاد ما: [Pinglish در Microsoft Store](https://apps.microsoft.com/detail/9PLPN1KMX104)** (ویندوز ۱۰/۱۱، ۶۴ بیتی).
با یک کلیک و بدون هیچ پیام هشدار امنیتی نصب می‌شود و خودش به‌روز می‌شود.

یا نصب‌کننده را از گیت‌هاب دانلود کنید:
**[⬇ Pinglish-Setup-&lt;version&gt;.exe](https://github.com/MindDriverTUWIEN/Pinglish/releases/latest)**.
اجرایش کنید، مراحل نصب را دنبال کنید و Pinglish را از منوی Start باز کنید.

به پایتون یا نرم‌افزار دیگری نیاز نیست. جزئیات در بخش [نصب](#installation).

<a id="screenshots"></a>
## تصاویر

<p align="center">
  <img src="docs/screenshots/main-window.png" alt="پنجرهٔ اصلی Pinglish پس از اجرا" width="720">
  <br><em>**برنامه هنگام باز شدن**: Pinglish Input، English Input، Persian Output و Suggested Alternatives.</em>
</p>

<p align="center">
  <img src="docs/screenshots/typing.png" alt="تایپ salam chetori? به سلام چطوری؟ تبدیل می‌شود" width="720">
  <br><em>با تایپ <code>salam chetori?</code> همان لحظه <code>سلام چطوری؟</code> ساخته می‌شود. با کلیک روی هر کلمه املاهای آن نمایش داده می‌شود.</em>
</p>

<p align="center">
  <img src="docs/screenshots/speech-alternatives.png" alt="جمله با فهرست املاهای باز" width="720">
  <br><em><code>salam hal shoma chetor ast?</code> ← <code>سلام حال شما چطور است؟</code>، با فهرست املاهای «حال» باز.</em>
</p>

## فهرست

- [دانلود](#download)
- [تصاویر](#screenshots)
- [امکانات](#features)
- [پیش‌نیازها](#requirements)
- [نصب](#installation)
- [استفاده](#usage)
- [کلید گفتار](#speech-key)
- [استفاده از کلید Google Cloud خودتان](#own-cloud-key)
- [تنظیمات و فایل‌های داده](#data-files)
- [نحوهٔ کار](#how-it-works)
- [ساختار پروژه](#project-structure)
- [بهبود واژه‌نامه](#dictionary)
- [ساخت نصب‌کننده](#building)
- [رفع مشکلات](#troubleshooting)
- [حریم خصوصی](#privacy)
- [سیاست امضای کد](#code-signing-policy)
- [مشارکت](#contributing)
- [قدردانی](#credits)
- [مجوز](#license)

<a id="features"></a>
## امکانات

- **تبدیل زنده.** بخش Persian Output با هر کلید به‌روز می‌شود.
- **املاهای پیشنهادی.** روی هر کلمه در Persian Output کلیک کنید تا املاهای
  دیگر را ببینید و درستش را انتخاب کنید. انتخاب شما از آن به بعد به خاطر سپرده می‌شود.
- **نشانه‌گذاری فارسی.** نشانه‌های `?` `,` `;` در متن فارسی به `؟` `،` `؛`
  تبدیل می‌شوند، ولی عددهایی مثل `1,000` ویرگول خود را نگه می‌دارند.
- **انگلیسی داخل گیومه انگلیسی می‌ماند.** عبارت داخل `" "` همان‌طور که نوشته‌اید
  می‌ماند: `man az "Agents" estefade mikonam` می‌شود
  `من از "Agents" استفاده می‌کنم`.
- **انگلیسی به فارسی.** در کادر سمت راست انگلیسی بنویسید تا فارسی آن ظاهر شود. این
  کار با مدل‌های [Firefox Translations](https://github.com/mozilla/translations) آفلاین و روی
  کامپیوتر شما انجام می‌شود. با کلید خودتان می‌توانید Google Translate یا
  Microsoft Translator را انتخاب کنید.
- **یاد بگیرید چطور نوشته می‌شود.** متن انگلیسی در کادر سمت چپ به پینگلیش هم نوشته
  می‌شود: *How was your day?* ← `roozat chetor bood?`. خط تیره کسرهٔ اضافه را نشان
  می‌دهد: `doost-e man` (دوست من).
- **معنی به انگلیسی.** معنی انگلیسی متن پینگلیش یا گفتار در کادر انگلیسی دیده
  می‌شود: `kheili delam barat tang shode` ← *I miss you so much*.
- **باز کردن در Google Translate.** با یک کلیک، سایت با متن شما باز می‌شود.
- **گفتار به متن (fa-IR).** دکمهٔ میکروفون را بزنید و فارسی صحبت کنید. کلمه‌ها
  همزمان با صحبت‌تان ظاهر می‌شوند و هر عبارت با نتیجهٔ نهایی تشخیص جایگزین می‌شود.
  - گفتهٔ شما به‌صورت پینگلیش در Pinglish Input هم نوشته می‌شود
    (`این هدفونی که گرفتی خیلی گرونه` → `in hedfooni ke gerefti kheili gerooneh`)
    تا بتوانید بعد از آن ادامهٔ متن را تایپ کنید.
  - نشانه‌گذاری با صدا: برای `؟` بگویید **علامت سوال**، برای `!` بگویید
    **علامت تعجب**، برای `.` بگویید **نقطه** و برای فاصله بگویید **فاصله**.
- **ابزارهای کلیپ‌بورد.** متن کلیپ‌بورد را تبدیل کنید، متن فارسی (یا هر دو متن)
  را کپی کنید، یا نتیجه را مستقیم در برنامه‌ای که با آن کار می‌کردید بچسبانید.
- **اجرا در پس‌زمینه.** بستن پنجره آن را به سینی سیستم (system tray) می‌برد.
  یک کلید میان‌بر سراسری آن را از هر برنامه‌ای برمی‌گرداند.
- **سازگار با نوار وظیفه.** با نام *Pinglish* و آیکون خودش سنجاق (pin) می‌شود.

<a id="requirements"></a>
## پیش‌نیازها

- ویندوز ۱۰ یا ۱۱، ۶۴ بیتی (برنامه از صدای WASAPI و رابط‌های پنجرهٔ Win32 استفاده می‌کند)
- فقط برای گفتار: میکروفون و اتصال اینترنت
- فقط برای اجرا از سورس: پایتون 3.11 یا جدیدتر

<a id="installation"></a>
## نصب

### برای کاربران: Microsoft Store (پیشنهادی)

1. [Pinglish را در Microsoft Store](https://apps.microsoft.com/detail/9PLPN1KMX104) باز کنید و روی **Get** (یا **Install**) کلیک کنید.
2. **Pinglish** را از منوی Start اجرا کنید.

نسخهٔ Store را مایکروسافت امضا کرده است، پس ویندوز هیچ هشداری نشان نمی‌دهد و برنامه
خودکار به‌روز می‌شود. ویندوز یک بار پیش از استفادهٔ Pinglish از میکروفون اجازه می‌گیرد.
برای اجرای خودکار با ویندوز، آن را در **Settings → Apps → Startup** روشن کنید.

### برای کاربران: نصب‌کننده از گیت‌هاب

1. فایل `Pinglish-Setup-<version>.exe` را از
   [آخرین نسخهٔ منتشرشده](https://github.com/MindDriverTUWIEN/Pinglish/releases/latest) دانلود کنید.
2. اجرایش کنید. برای حساب کاربری شما نصب می‌شود و به دسترسی مدیر (admin) نیاز ندارد.
   می‌توانید آیکون دسکتاپ بسازید و اجازه دهید Pinglish با ویندوز شروع شود.
3. **Pinglish** را از منوی Start اجرا کنید.

</div>

> [!NOTE]
> نصب‌کننده امضای دیجیتال ندارد، به همین دلیل Windows SmartScreen ممکن است پیام
> *«Windows protected your PC»* را نشان دهد. روی **More info** و سپس **Run anyway**
> کلیک کنید. برای هر نسخه چک‌سام SHA-256 نصب‌کننده منتشر می‌شود تا بتوانید فایل را
> با `Get-FileHash .\Pinglish-Setup-<version>.exe` بررسی کنید.

<div dir="rtl">

برای حذف برنامه از **Settings ← Apps ← Installed apps ← Pinglish** استفاده کنید.
اصلاح‌ها و تنظیمات شما در `%LOCALAPPDATA%\Pinglish` باقی می‌مانند.

### برای توسعه‌دهندگان: اجرا از سورس

```powershell
git clone https://github.com/MindDriverTUWIEN/Pinglish.git
cd Pinglish

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/get_models.py   # offline translation models, about 35 MB
```

نسخهٔ وابستگی‌ها ثابت شده است. رابط کاربری برای Flet 0.85 نوشته شده و با
Flet 1.x سازگار نیست.

<a id="usage"></a>
## استفاده

برنامه را با یکی از این‌ها اجرا کنید:

| اجراکننده | چه زمانی |
|---|---|
| `launch-hidden.vbs` | استفادهٔ روزمره، بدون پنجرهٔ کنسول |
| `create-desktop-shortcut.ps1` | یک بار اجرا کنید تا میان‌بری برای اجراکنندهٔ بالا روی دسکتاپ ساخته شود |
| `run.bat` | عیب‌یابی؛ خطاها را در کنسول نشان می‌دهد |
| `python main.py` | از داخل محیط مجازی فعال‌شده |

پنجره چهار بخش دارد که در پنجرهٔ باریک زیر هم قرار می‌گیرند:

1. **Pinglish Input** و در سمت راست آن **English Input**. کادری که آخرین بار در آن
   نوشته‌اید کادر دیگر را پر می‌کند؛ پس جمله را همیشه به پینگلیش، انگلیسی و فارسی می‌بینید.
2. **Persian Output**: متن تبدیل‌شده یا ترجمه‌شده، با دکمهٔ میکروفون در عنوان آن.
3. **Suggested Alternatives**: تا روی کلمه‌ای در Persian Output کلیک نکنید
   خالی است. املای درست را از فهرست کشویی انتخاب کنید یا کلمهٔ خودتان را به فارسی
   یا انگلیسی بنویسید. برای پینگلیش تایپ‌شده، برنامه آن کلمه را به خاطر می‌سپارد.

پنجره از حالت روشن یا تیرهٔ ویندوز پیروی می‌کند. می‌توانید آن را تا اندازهٔ ۳۶۰ × ۴۸۰
کوچک کنید یا روی نمایشگر بزرگ به کار ببرید: اندازهٔ نوشته‌ها همیشه بین یک حداقل و یک
حداکثر می‌ماند و هر سطر در کادرهای متن حداکثر حدود ۷۰ نویسه جا می‌گیرد.

برای استفاده از سرویس آنلاین در کادر انگلیسی، روی نماد تنظیم در عنوان آن کلیک کنید،
Google یا Microsoft را انتخاب و کلید خودتان را وارد کنید. پیش‌فرض ترجمهٔ آفلاین است و
اگر سرویس در دسترس نباشد هم از آن استفاده می‌شود. ترجمهٔ ماشینی، به‌ویژه در
اصطلاح‌ها، اشتباه می‌کند؛ متن‌های مهم را بررسی کنید.

کلید **Live convert** هر بار که برنامه شروع می‌شود روشن است. اگر خاموشش کنید،
تبدیل فقط با زدن **Convert** انجام می‌شود.

### کلیدهای میان‌بر

| میان‌بر | کار |
|---|---|
| `Ctrl` + `D` (`Strg` + `D`) | نمایش پنجره از هر برنامه‌ای |
| `Esc` | توقف میکروفون |
| `Ctrl` + `Shift` + `Q` | خروج کامل (دکمهٔ X فقط پنجره را به سینی سیستم می‌برد) |

### صحبت کردن

دکمهٔ میکروفون را بزنید و صبر کنید تا نوار وضعیت **Listening on …** را نشان
دهد. هدست بلوتوث حدود یک ثانیه وقت لازم دارد تا به حالت تماس برود. طبیعی صحبت
کنید: یک مکث کوتاه عبارت را تمام می‌کند و میکروفون روشن می‌ماند تا دوباره آن را
بزنید یا `Esc` را فشار دهید. آخرین کلمه‌ها پیش از توقف هم حفظ می‌شوند.

<a id="speech-key"></a>
## کلید گفتار

تشخیص گفتار صدا را به `www.google.com/speech-api/v2/recognize` (`fa-IR`)
می‌فرستد؛ همان سرویس مستندنشده‌ای که Chrome برای دیکتهٔ خودش به کار می‌برد.
این سرویس، Speech-to-Text پولی Google Cloud نیست.

**نیازی به تنظیم نیست: میکروفون بلافاصله پس از نصب کار می‌کند.** این سرویس فقط
یک پارامتر کلید می‌خواهد و برنامه کلید عمومی Chromium را در خود دارد
(`_DEFAULT_SPEECH_KEY` در `speech_fa.py`). این همان کلید پیش‌فرضی است که
کتابخانهٔ متن‌باز [SpeechRecognition](https://github.com/Uberi/speech_recognition)
برای `recognize_google()` استفاده می‌کند. به حساب Google شما یا هیچ‌کس دیگری
وصل نیست، پس هزینه‌ای ایجاد نمی‌شود. نه حساب Google لازم دارید و نه کلید شخصی.

برای استفاده از کلید دیگری برای این سرویس (جایگزین کلید داخلی می‌شود):

```powershell
# Option 1: a local file that git ignores
Set-Content data\speech_key.txt "another-key"

# Option 2: an environment variable
setx GOOGLE_SPEECH_KEY "another-key"
```

</div>

> [!NOTE]
> این سرویس غیررسمی است. Google هیچ محدودیت یا تضمینی برای آن منتشر نکرده و
> ممکن است هر زمان آن را محدود یا خاموش کند. در آن صورت میکروفون کار نمی‌کند،
> ولی تبدیل متن آسیبی نمی‌بیند و می‌توانید به
> [کلید Google Cloud خودتان](#own-cloud-key) بروید.

<div dir="rtl">

تبدیل متن کاملاً آفلاین کار می‌کند.

<a id="own-cloud-key"></a>
## استفاده از کلید Google Cloud خودتان

اگر سرویس رایگان از کار بیفتد، یا سرویس رسمی را ترجیح دهید، برنامه می‌تواند از
[Speech-to-Text API](https://cloud.google.com/speech-to-text) گوگل کلاد با کلید
خودتان استفاده کند. وقتی این کلید تنظیم شده باشد، همیشه به‌جای سرویس رایگان به
کار می‌رود.

1. در [کنسول Google Cloud](https://console.cloud.google.com/) یک پروژه بسازید یا
   انتخاب کنید و **Cloud Speech-to-Text API** را فعال کنید. حتی برای سهمیهٔ
   رایگان هم یک حساب پرداخت (billing) لازم است.
2. در **APIs & Services → Credentials** گزینهٔ **Create credentials → API key**
   را بزنید. کلید را به Cloud Speech-to-Text API محدود کنید.
3. کلید را به یکی از این دو روش اضافه کنید و برنامه را دوباره اجرا کنید:

   ```powershell
   # Option 1: a local file that git ignores
   Set-Content data\google_cloud_key.txt "your-cloud-key"

   # Option 2: an environment variable
   setx GOOGLE_CLOUD_SPEECH_KEY "your-cloud-key"
   ```

برای بازگشت به سرویس رایگان، فایل `data\google_cloud_key.txt` یا آن متغیر را
حذف کنید. اگر Google کلید شما را نپذیرد، نوار وضعیت دلیلش را نشان می‌دهد؛ مثلاً
*API key not valid*.

</div>

> [!WARNING]
> **هزینه‌ها.** Google Cloud سهمیهٔ رایگان ماهانه‌ای از دقیقه‌های Speech-to-Text
> دارد و بعد از آن برای هر دقیقهٔ صدا هزینه می‌گیرد؛
> [قیمت‌های Google](https://cloud.google.com/speech-to-text/pricing) را ببینید.
> هنگام صحبت، برنامه برای هر به‌روزرسانی زنده عبارتِ در حال رشد را دوباره
> می‌فرستد، پس صدای محاسبه‌شده چند برابرِ زمانی است که واقعاً صحبت می‌کنید.
> در پروژه‌تان یک [هشدار بودجه](https://cloud.google.com/billing/docs/how-to/budgets)
> تنظیم کنید و هرگز کلیدتان را منتشر نکنید.

<div dir="rtl">

<a id="data-files"></a>
## تنظیمات و فایل‌های داده

فایل‌های کاربر در نسخهٔ نصب‌شده در `%LOCALAPPDATA%\Pinglish` و هنگام اجرا از سورس
در `data/` نگه داشته می‌شوند (git آن‌ها را به‌جز واژه‌نامهٔ همراه برنامه نادیده می‌گیرد).

| فایل | محتوا |
|---|---|
| `data/community_dict.txt` | واژه‌نامهٔ اصلی پینگلیش ← فارسی (همراه برنامه) |
| `data/user_corrections.txt` | املاهایی که در Suggested Alternatives انتخاب کرده‌اید |
| `data/settings.json` | کلید میان‌بر، کپی خودکار و اندازهٔ پنجره |
| `data/speech_key.txt` | اختیاری: جایگزین کلید داخلی سرویس رایگان |
| `data/google_cloud_key.txt` | اختیاری: کلید Google Cloud خودتان |
| `data/translate_online.json` | اختیاری: سرویس ترجمهٔ آنلاین و کلید آن |
| `data/finglish_launch.log` | گزارش راه‌اندازی و میکروفون برای عیب‌یابی |

<a id="how-it-works"></a>
## نحوهٔ کار

**تبدیل متن** در سه لایه انجام می‌شود و لایه‌های بعدی اولویت دارند:

1. موتور قاعده‌ها و بسامد واژه‌های [finglish](https://github.com/elektito/finglish)
2. واژه‌نامهٔ جمعی در `data/community_dict.txt` (حدود ۲٬۷۰۰ مدخل)
3. اصلاحیه‌های داخلی و اصلاح‌های خود شما

**گفتار** با `sounddevice` در حالت اشتراکی WASAPI ضبط می‌شود و هدست اولویت
دارد. یک دروازهٔ تشخیص صدا آن را به عبارت‌ها تقسیم می‌کند؛ نتیجه‌های موقت و
نهایی از سرویس تشخیص می‌آیند و همان لحظه روی حلقهٔ رویداد Flet نمایش داده
می‌شوند. فارسیِ تشخیص‌داده‌شده با `to_finglish()` در `converter.py` دوباره به
پینگلیش برگردانده می‌شود؛ این تابع واژه‌نامه‌ها را برعکس به کار می‌برد و بررسی
می‌کند که هر املا دوباره به همان کلمه تبدیل شود.

<a id="project-structure"></a>
## ساختار پروژه

```text
Pinglish/
├── main.py                    # Flet UI, tray icon, hotkeys, mic wiring
├── converter.py               # Pinglish ⇄ Persian conversion and punctuation
├── paths.py                   # Where resources and user files live
├── translator.py              # Offline English ⇄ Persian translation (NumPy)
├── sentences.py               # Sentence ends for the translator
├── look.py                    # Light and dark colours, text sizes, window layout
├── translate_online.py        # Optional Google / Microsoft translation
├── speech_fa.py               # Microphone capture and Persian speech recognition
├── community_patches.py       # Hand-curated spellings merged at runtime
├── data/
│   ├── community_dict.txt     # Shipped dictionary
│   ├── community_dict_meta.json
│   ├── pronunciation.tsv      # Pronunciation in Pinglish
│   └── sentence_ends.tsv      # Sentence ends
├── assets/                    # Icons and the Vazirmatn font
├── docs/screenshots/          # Images used in the README
├── scripts/
│   ├── build_community_dict.py
│   ├── build_pronunciation.py
│   ├── build_sentence_ends.py
│   └── get_models.py          # Downloads the translation models
├── launch-hidden.vbs          # Console-free launcher
├── create-desktop-shortcut.ps1
├── run.bat / run.ps1          # Launchers with a console, for debugging
├── installer/                 # pinglish.spec, pinglish.iss, build.ps1
├── build_windows.ps1          # Alternative build with flet build (needs Flutter)
└── requirements.txt
```

<a id="dictionary"></a>
## بهبود واژه‌نامه

برای اصلاح یک املا برای خودتان، روی کلمه در Persian Output کلیک کنید و املای
درست را انتخاب کنید. برای بهبود آن برای همه:

- یک خط `finglish<TAB>persian` به `data/community_dict.txt` اضافه کنید، یا
- مدخل‌ها را به `community_patches.py` یا `EXTRA_ENTRIES` در
  `scripts/build_community_dict.py` اضافه کنید و دوباره بسازید:

```powershell
python scripts/build_community_dict.py
```

<a id="building"></a>
## ساخت نصب‌کننده

به تنظیمات اجرا از سورس (بالا)، [PyInstaller](https://pyinstaller.org/) و
[Inno Setup](https://jrsoftware.org/isinfo.php) نسخهٔ ۶ یا ۷ نیاز دارد.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\installer\build.ps1 -Version 1.09
```

این دستور `dist\Pinglish\Pinglish.exe` را می‌سازد (با PyInstaller؛ برنامهٔ پنجرهٔ
Flet داخل آن است، پس هنگام اجرا چیزی دانلود نمی‌شود) و نصب‌کنندهٔ
`dist\Pinglish-Setup-1.09.exe` را. نصب‌کننده را همراه با چک‌سام SHA-256 آن، که
اسکریپت نمایش می‌دهد، در یک Release گیت‌هاب بارگذاری کنید.

<a id="troubleshooting"></a>
## رفع مشکلات

| مشکل | راه‌حل |
|---|---|
| تایپ کاری نمی‌کند | مطمئن شوید **Live convert** روشن است، یا **Convert** را بزنید. |
| اولین کلمه‌ای که می‌گویید جا می‌افتد | پیش از صحبت صبر کنید تا **Listening on …** ظاهر شود. |
| «… sends no sound» | هدست را از جعبه‌اش دربیاورید یا دوباره وصلش کنید. |
| «Google's free speech service refused the request» | اتصال اینترنت را بررسی کنید، یا از [کلید Google Cloud خودتان](#own-cloud-key) استفاده کنید. |
| «Your Google Cloud key was refused: …» | کلید، فعال بودن Speech-to-Text API و تنظیم حساب پرداخت را بررسی کنید. |
| در شروع چیزی نمایش داده نمی‌شود | `run.bat` را اجرا کنید تا خطاها را ببینید، و `data/finglish_launch.log` را بخوانید. |
| سنجاق قدیمی «Flet description» نشان می‌دهد | آن را از نوار وظیفه بردارید، برنامه را اجرا کنید و دوباره سنجاقش کنید. |

<a id="privacy"></a>
## حریم خصوصی

- تبدیل متن و ترجمهٔ آفلاین کاملاً روی کامپیوتر شما انجام می‌شود.
- فقط اگر برای کادر انگلیسی Google یا Microsoft را انتخاب کنید، متن آن کادر به همان
  سرویس فرستاده می‌شود. دکمهٔ Google Translate مرورگر را با متن شما باز می‌کند.
- وقتی از میکروفون استفاده می‌کنید، صدای شما برای تشخیص به سرویس گفتار Google
  فرستاده می‌شود. وقتی میکروفون خاموش است چیزی فرستاده نمی‌شود.
- نصب‌کننده این را نشان می‌دهد و اجازه می‌دهد تشخیص گفتار را خاموش کنید.
- اصلاح‌ها و تنظیمات روی کامپیوتر شما می‌مانند.

متن کامل: [سیاست حفظ حریم خصوصی](PRIVACY.md).

<a id="code-signing-policy"></a>
## سیاست امضای کد (Code signing policy)

نصب‌کننده **هنوز امضای دیجیتال (code signing) ندارد**. امضای کد نشان می‌دهد چه کسی
فایل را منتشر کرده است؛ بدون آن، Windows SmartScreen پیام
*"Windows protected your PC"* را نشان می‌دهد (روی **More info → Run anyway** کلیک کنید).
امضای کد در برنامه است، وقتی پروژه بتواند گواهی رایگان متن‌باز بگیرد یا از یک گواهی
کم‌هزینه استفاده کند.

تا آن زمان می‌توانید اصل بودن نصب‌کننده را این‌طور بررسی کنید:

- نصب‌کننده‌ها فقط از کد منبع عمومی همین مخزن و با workflow گیت‌هاب
  [`build-installer.yml`](.github/workflows/build-installer.yml) روی ماشین‌های خود
  گیت‌هاب ساخته می‌شوند.
- برای هر نسخه، چک‌سام SHA-256 نصب‌کننده نوشته شده است. آن را در PowerShell با
  `Get-FileHash .\Pinglish-Setup-<version>.exe` مقایسه کنید.
- Pinglish را فقط از
  [صفحهٔ نسخه‌ها (Releases)](https://github.com/MindDriverTUWIEN/Pinglish/releases)
  همین مخزن دانلود کنید.
- مشارکت‌کنندگان و بازبینان (Committers and reviewers): [MindDriverTUWIEN](https://github.com/MindDriverTUWIEN)
- تأییدکنندگان (Approvers): [MindDriverTUWIEN](https://github.com/MindDriverTUWIEN)
- حریم خصوصی: این برنامه هیچ اطلاعاتی به سیستم‌های دیگر نمی‌فرستد، مگر وقتی کاربر
  دکمهٔ میکروفون را بزند (گفتار ضبط‌شده برای تشخیص به Google فرستاده می‌شود)، سرویس
  ترجمهٔ آنلاین را انتخاب کند یا Google Translate را باز کند، همان‌طور که در [سیاست حفظ حریم خصوصی](PRIVACY.md) آمده است. تشخیص گفتار
  را می‌توان هنگام نصب خاموش کرد.

جزئیات: [docs/code-signing.md](docs/code-signing.md).

<a id="contributing"></a>
## مشارکت

گزارش مشکل (issue) و pull request خوش‌آمدند؛ به‌ویژه اصلاح‌های واژه‌نامه. لطفاً
بنویسید چه پینگلیشی تایپ کردید، چه نتیجه‌ای گرفتید و چه انتظاری داشتید.

<a id="credits"></a>
## قدردانی

- موتور تبدیل و فهرست پایهٔ واژه‌ها:
  [elektito/finglish](https://github.com/elektito/finglish) (MIT)
- رابط کاربری: [Flet](https://flet.dev/)
- مدل‌های ترجمه: [Firefox Translations](https://github.com/mozilla/translations)
  (Mozilla Public License 2.0)، [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
- قلم: [Vazirmatn](https://github.com/rastikerdar/vazirmatn)
  (SIL Open Font License، فایل `assets/fonts/OFL.txt` را ببینید)
- صدا: [python-sounddevice](https://github.com/spatialaudio/python-sounddevice)
- سینی سیستم و ابزارهای کمکی: pystray، Pillow، pyperclip، keyboard، pyautogui

<a id="license"></a>
## مجوز

منتشرشده تحت [مجوز MIT](LICENSE).

</div>
