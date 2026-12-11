# Як завантажити МГП у Google Play (збірка з папки `google-play`)

У папці `google-play` лежить **`MHP-v<номер>-release-UNSIGNED.aab`** — архів для Play Market,
зібраний з релізного коду (мінімізований, без дозволів), але **ще не підписаний**. Google Play приймає
лише архів, підписаний вашим ключем завантаження (upload key). Ключ лишається тільки у вас: його не
надсилають у чат і не кладуть у репозиторій.

## Варіант 1 — підписати на своєму комп'ютері (найпростіше)

Потрібна Java (є в Android Studio). Якщо ключа ще немає — створіть його один раз і збережіть
файл `upload.jks` та паролі в надійному місці (без них оновлення не завантажити, лише через скидання ключа в Play Console):

    keytool -genkeypair -v -keystore upload.jks -alias upload -keyalg RSA -keysize 4096 -validity 10000

Підписати архів:

    jarsigner -keystore upload.jks -signedjar MHP-v29-release.aab MHP-v29-release-UNSIGNED.aab upload

Перевірити: `jarsigner -verify MHP-v29-release.aab` → `jar verified`.
Завантажити `MHP-v29-release.aab` у Play Console → Тестування → Внутрішнє тестування → Створити випуск.
При першому завантаженні погодьтеся на **Play App Signing** (Google зберігає ключ підпису додатку,
ваш ключ — лише для завантаження).

## Варіант 2 — підписаний архів збирає CI

Додайте в приватний репозиторій (Settings → Secrets and variables → Actions) чотири секрети
з `SIGNING.md`: `MHP_UPLOAD_KEYSTORE_BASE64`, `MHP_UPLOAD_KEY_ALIAS`, `MHP_UPLOAD_STORE_PASSWORD`,
`MHP_UPLOAD_KEY_PASSWORD`, і запустіть збірку з `release=true`.

## Що ще потрібно для сторінки в Play

- тексти: `STORE_LISTING.md` (uk, en); анкети: `APP_CONTENT.md`; покроково: `PLAY_CONSOLE_CHECKLIST.md`;
- політика конфіденційності: `PRIVACY_POLICY.md` / `privacy-policy.html` (потрібна публічна адреса);
- графіка: `play-assets/` — значок 512×512, графіка 1024×500, скриншоти телефона 1080×1920 і
  планшета 1600×2560 (українською й англійською) з поточної збірки;
- `MHP-v<номер>-mapping.txt` — завантажити в Play Console до випуску (розшифровка звітів про збої).

Важливо: APK з папки `testers` підписаний **публічним тестовим ключем** — він лише для тестувальників
і в Play не завантажується. Застосунок з Play не встановиться поверх тестового APK (різні підписи):
тестувальникам перед установкою з Play треба зберегти прогрес (Налаштування → Експорт) і видалити тестову версію.
