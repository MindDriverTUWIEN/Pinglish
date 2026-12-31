# Privacy policy

**English** | [فارسی](#فارسی)

Pinglish has no accounts, no analytics, no telemetry and no ads.

## What stays on your PC

- Everything you type and its conversion to Persian. Text conversion runs
  entirely on your PC.
- Offline translation between English and Persian, which is the default. The
  English meaning of Pinglish or spoken text is always made on your PC.
- Your spelling corrections, settings and the start-up log, in
  `%LOCALAPPDATA%\Pinglish` (installed) or `data\` (run from source).

## What is sent when you use the microphone

When you press the mic button, Pinglish records your speech and sends the audio
over HTTPS to Google for speech recognition, phrase by phrase, until you stop
it. Nothing is recorded or sent while the mic is off.

- By default, audio goes to Google's web speech service
  (`www.google.com/speech-api`), the one Chrome uses for dictation.
- If you set your own Google Cloud key, audio goes to Google Cloud
  Speech-to-Text in your own Google Cloud project instead.

Google processes this audio under its own terms:
[Google Privacy Policy](https://policies.google.com/privacy).
Pinglish itself does not store your audio.

## Online translation, only if you choose it

- The English box translates offline unless you choose Google Translate or
  Microsoft Translator in its settings and enter your own key. From then on, the
  text in the English box is sent over HTTPS to that service while you type.
  Choose "Offline on this PC" to stop this.
- "Open in Google Translate" opens your browser and hands the current text to
  `translate.google.com`. This happens only when you click the button.
- Your key is saved on your PC in `translate_online.json`, without encryption, and is
  sent only to the service it belongs to.

These services process the text under their own terms:
[Google Privacy Policy](https://policies.google.com/privacy),
[Microsoft Privacy Statement](https://privacy.microsoft.com/privacystatement).

## Turning speech recognition off

- During installation, untick **Enable speech recognition**. The mic button
  then does nothing and no audio is ever sent. Run the installer again to
  change this choice.
- Or simply don't press the mic button.

## Questions

Open an issue at <https://github.com/MindDriverTUWIEN/Pinglish/issues>.

---

<div dir="rtl">

## فارسی

Pinglish هیچ حساب کاربری، آمارگیری، داده‌فرستی خودکار (telemetry) یا تبلیغی ندارد.

### چه چیزی روی کامپیوتر شما می‌ماند

- هرچه تایپ می‌کنید و تبدیل آن به فارسی. تبدیل متن کاملاً روی کامپیوتر شما انجام می‌شود.
- ترجمهٔ آفلاین میان انگلیسی و فارسی، که حالت پیش‌فرض است. معنی انگلیسی متن
  پینگلیش یا گفتار همیشه روی کامپیوتر شما ساخته می‌شود.
- اصلاح‌های املایی، تنظیمات و گزارش راه‌اندازی، در `%LOCALAPPDATA%\Pinglish`
  (نسخهٔ نصب‌شده) یا `data\` (اجرا از سورس).

### چه چیزی هنگام استفاده از میکروفون فرستاده می‌شود

وقتی دکمهٔ میکروفون را می‌زنید، Pinglish گفتار شما را ضبط می‌کند و صدا را عبارت به
عبارت با HTTPS برای تشخیص گفتار به Google می‌فرستد، تا وقتی که آن را متوقف کنید.
وقتی میکروفون خاموش است هیچ چیزی ضبط یا فرستاده نمی‌شود.

- به‌طور پیش‌فرض صدا به سرویس گفتار وب Google (`www.google.com/speech-api`) می‌رود؛
  همان سرویسی که Chrome برای دیکته به کار می‌برد.
- اگر کلید Google Cloud خودتان را تنظیم کنید، صدا به‌جای آن به Google Cloud
  Speech-to-Text در پروژهٔ Google Cloud خودتان می‌رود.

Google این صدا را طبق شرایط خودش پردازش می‌کند:
[سیاست حفظ حریم خصوصی Google](https://policies.google.com/privacy).
خود Pinglish صدای شما را ذخیره نمی‌کند.

### ترجمهٔ آنلاین، فقط اگر خودتان انتخاب کنید

- کادر انگلیسی آفلاین ترجمه می‌کند، مگر این‌که در تنظیمات آن Google Translate یا
  Microsoft Translator را انتخاب و کلید خودتان را وارد کنید. از آن پس، متن کادر
  انگلیسی هنگام نوشتن با HTTPS به همان سرویس فرستاده می‌شود. برای توقف،
  «Offline on this PC» را انتخاب کنید.
- دکمهٔ «Open in Google Translate» مرورگر را باز می‌کند و متن فعلی را به
  `translate.google.com` می‌دهد؛ فقط وقتی روی آن کلیک کنید.
- کلید شما بدون رمزگذاری در فایل `translate_online.json` روی کامپیوترتان ذخیره و فقط به
  سرویس خودش فرستاده می‌شود.

این سرویس‌ها متن را طبق شرایط خودشان پردازش می‌کنند:
[Google](https://policies.google.com/privacy)،
[Microsoft](https://privacy.microsoft.com/privacystatement).

### خاموش کردن تشخیص گفتار

- هنگام نصب، تیک **Enable speech recognition** را بردارید. در این صورت دکمهٔ میکروفون
  کاری نمی‌کند و هیچ صدایی فرستاده نمی‌شود. برای تغییر این انتخاب، نصب‌کننده را دوباره اجرا کنید.
- یا به‌سادگی دکمهٔ میکروفون را نزنید.

### پرسش‌ها

در <https://github.com/MindDriverTUWIEN/Pinglish/issues> یک issue باز کنید.

</div>
