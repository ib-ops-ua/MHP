# Підпис релізу для Google Play

## Які бувають збірки й ключі

| Збірка | Формат | Ключ | Налагодження | Для кого | Звідки |
|---|---|---|---|---|---|
| Тестовий APK (debug) | APK | постійний тестовий ключ `android/app/wow-test.keystore` (публічний) | так | розробка, перші ручні тести | GitHub Actions → `wow-test-apks` → `app-debug.apk` |
| QA APK | APK | той самий тестовий ключ | ні; релізний код з мінімізацією, лише WebView відкритий для автотесту | автотести на емуляторі | GitHub Actions → `wow-test-apks` → `app-qa.apk` |
| Реліз для Google Play | AAB | **ваш ключ завантаження** (upload key) із секретів GitHub | ні | закрите тестування і публікація через Play | GitHub Actions з **release** → `wow-release-aab-apk` |
| Те, що отримують користувачі Play | APK, які робить Google | **ключ підпису застосунку**, що зберігає Google (Play App Signing) | ні | усі | Google Play |

- Тестовий ключ публічний навмисно: він потрібен лише для того, щоб тестові APK ставилися один
  поверх одного. Для Google Play він не годиться і ніколи не використовується.
- Тестові APK і версія з Google Play підписані різними ключами, тож одна поверх іншої не стане.
  Тестувальник переходить на версію з Play через резервну копію (`TESTER_UPDATE.md`).
  Після початку закритого тестування тестувальники отримують оновлення **лише через Play**.
- Без усіх чотирьох секретів запуск з **release** завершується помилкою — непідписаний AAB
  більше не створюється, щоб його не сплутали з релізом.
- **Ніколи** не надсилайте в чат (людям чи ШІ) сам ключ, його base64 або паролі.

## Захист секретів (рекомендовано)

Репозиторій → Settings → Environments → New environment `play-release`:
- Deployment branches: лише `main` (або гілка релізу);
- Required reviewers: ви;
- перенесіть 4 секрети `MHP_UPLOAD_*` з Repository secrets у секрети цього середовища.

Тоді секрети доступні лише запуску з дозволеної гілки й лише після вашого підтвердження.
Повідомте розробника — він додасть `environment: play-release` до кроку релізу.

Google Play приймає лише підписаний AAB. Схема: **Play App Signing** — Google зберігає ключ
підпису застосунку, а ви підписуєте завантаження своїм **ключем завантаження (upload key)**.
Якщо ключ завантаження загубиться, його можна скинути через підтримку Play. Ключ підпису
застосунку загубити неможливо: він у Google.

Ключ і паролі **ніколи** не потрапляють у репозиторій. Збірка бере їх із секретів GitHub.

## 1. Створити ключ завантаження (один раз, на своєму комп'ютері)

Потрібна Java (JDK 17+), команда `keytool` іде разом з нею.

```sh
keytool -genkeypair -v \
  -keystore wow-upload.jks \
  -alias wow-upload \
  -keyalg RSA -keysize 4096 -validity 10000
```

Keytool запитає пароль сховища, пароль ключа та ім'я/організацію (можна вказати своє ім'я).
Збережіть `wow-upload.jks` і обидва паролі в менеджері паролів і ще в одному надійному місці.

## 2. Перетворити ключ на текст для секрету

```sh
# Linux
base64 -w0 wow-upload.jks > wow-upload.b64
# macOS
base64 -i wow-upload.jks -o wow-upload.b64
# Windows PowerShell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("wow-upload.jks")) | Out-File -Encoding ascii wow-upload.b64
```

## 3. Додати 4 секрети в GitHub

Репозиторій → Settings → Secrets and variables → Actions → New repository secret:

| Назва секрету | Значення |
|---|---|
| `MHP_UPLOAD_KEYSTORE_BASE64` | увесь вміст файлу `wow-upload.b64` |
| `MHP_UPLOAD_KEY_ALIAS` | `wow-upload` |
| `MHP_UPLOAD_STORE_PASSWORD` | пароль сховища |
| `MHP_UPLOAD_KEY_PASSWORD` | пароль ключа |

Після цього видаліть `wow-upload.b64` з диска (сам `.jks` залиште в безпечному місці).

## 4. Зібрати підписаний реліз

GitHub → Actions → **WOW 0.7 Android (manual)** → Run workflow → гілка з релізом → увімкнути
**release** → Run. Після завершення в розділі Artifacts буде `wow-release-aab-apk`
(зберігається 3 дні — завантажте одразу):

- `app-release.aab` — завантажити в Play Console;
- `app-release.apk` — для встановлення тестувальникам напряму;
- `mapping.txt` — завантажити в Play Console разом з AAB (розшифровка звітів про збої).

Без секретів запуск з **release** завершиться помилкою (непідписаний AAB не створюється).

## 5. Перше завантаження в Play Console

Під час першого завантаження AAB Play запропонує Play App Signing — погодьтеся
(«Use Google-generated key»). Після цього Play підписуватиме застосунок сам, а ваш ключ
стане ключем завантаження.

## Номер версії

Єдине джерело — файл `android/version.properties` (`versionCode`, `versionName`). Debug, qa і
релізний AAB беруть номер звідти, тож тестовий APK і збірка для Play не розходяться (аудит QA-013).

- `versionCode` лише зростає: +1 для кожної збірки, яку отримує хоч хтось — тестувальник чи Google Play.
- Уже видано: 19 — перший тестовий APK, 20 і 21 — `app-qa.apk` від 08.12.2026, 22 — збірка з юридичними правками.
- Перший AAB для Play отримає той номер, що стоїть у файлі на момент збірки (зараз 22).
- CI перевіряє, що релізна конфігурація бере цей самий номер, не debuggable і з вимкненим
  налагодженням WebView (крок «Release configuration check»).
