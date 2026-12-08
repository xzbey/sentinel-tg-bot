# Sentinel-2 Telegram Bot 🌍🛰️

Бот для Telegram, который по названию места, координатам или файлу GeoJSON находит наименее облачный снимок Sentinel-2 L2A за указанный период, присылает его вместе с GeoTIFF и позволяет дешифрировать снимок прямо в чате: считать спектральные индексы, строить композиты, классифицировать и векторизовать.

**Бот в Telegram:** [@sentinel2_geo_bot](https://t.me/sentinel2_geo_bot)

## Возможности

**Поиск снимка**
- Ввод зоны: название места, адрес или координаты точки (геокодирование через OpenStreetMap Nominatim) либо файл GeoJSON с точкой, полигоном или мультиполигоном (до 20 МБ, берется первый объект файла).
- Интерактивный диалог: радиус зоны (0.1-50 км) и временной интервал.
- Выбор снимка в два этапа: из каталога берутся метаданные до 200 снимков и 5 лучших по облачности тайла, затем облачность пересчитывается по слою SCL (классы 8, 9, 10) только внутри зоны, и выбирается снимок с минимальным значением.
- Результат: фото-превью и GeoTIFF с геопривязкой (B04, B03, B02 и dataMask, float32). В подписи: адрес, охват, ID и дата снимка, облачность, разрешение и размер.
- Разрешение 10 м, для большой зоны 20 или 60 м, максимум 2500 пикселей по стороне (ограничение Process API Sentinel Hub).
- Проверки размера файла в самом боте нет. Ограничение задает локальный Bot API сервер: до 2000 МБ (см. раздел ниже). Ограничение облачного Telegram в 50 МБ не действует.
- Система координат: WGS84 (EPSG:4326). GeoJSON в другой системе координат перепроецируется автоматически.

**Обработка снимка** (кнопки под результатом)
- **Индексы:** NDVI, MNDWI, NDWI, NBR, NDBI. Картинка с фиксированной цветовой шкалой от -1 до 1 и GeoTIFF с одним каналом.
- **Композиты:** готовые наборы (Ложный ИК, SWIR, Сельхоз) и свой набор до 13 каналов (B01-B09, B8A, B11, B12, SCL). Картинка для 1-3 каналов, GeoTIFF со всеми выбранными каналами.
- **Классификация:** вода, застройка / открытый грунт, растительность, прочее. Пороговые правила по индексам и каналам, очистка шума, кнопки "больше / меньше" для подстройки порогов. Результат: карта с легендой и GeoTIFF с кодами классов (uint8).
- **Векторизация:** карта классов превращается в полигоны, результат отправляется файлом GeoPackage (.gpkg) с полями `class_type`, `class_name`, `area_km2`.

**Справка:** `/guide` (общая инструкция), `/indices`, `/composites`, `/class`, `/vector` (по разделам).

## Как это работает

1. Пользователь вводит локацию или отправляет GeoJSON.
2. Бот запрашивает радиус (для точки) и временной интервал (ГГГГ-ММ-ДД ГГГГ-ММ-ДД).
3. Локация преобразуется в геометрию в WGS84 (для точки и адреса: bbox с учетом широтной поправки).
4. Sentinel Hub Catalog API ищет снимки Sentinel-2 L2A в этой зоне и интервале (до 200 записей), оставляются 5 с наименьшей облачностью тайла.
5. Для каждого из 5 кандидатов запрашиваются SCL и dataMask с разрешением 60 м и считается доля облачных пикселей внутри зоны. Выбирается снимок с минимальной долей.
6. Sentinel Hub Process API запрашивает каналы B04, B03, B02 и dataMask выбранного снимка.
7. Бот отправляет превью и GeoTIFF. Снимок сохраняется в сессии пользователя.
8. Для индексов, композитов и классификации недостающие каналы докачиваются одним запросом при первом нажатии кнопки, дальше все считается локально из сессии.

Все запросы бота к Telegram идут через локальный Bot API сервер.

## Локальный Bot API сервер

Облачный Bot API (`api.telegram.org`) принимает от бота файлы не больше 50 МБ, а GeoTIFF для большой зоны или композита из нескольких каналов может быть заметно больше. Поэтому рядом с ботом запущен собственный экземпляр Telegram Bot API сервера ([tdlib/telegram-bot-api](https://github.com/tdlib/telegram-bot-api), открытый исходный код) в режиме `--local`.

```
бот -> telegram-bot-api (Docker, VPS) -> Telegram
```

Что это дает и как устроено:
- Загрузка файлов до 2000 МБ вместо 50 МБ. Скачивание файлов от пользователей без ограничения размера (для GeoJSON в боте свой лимит 20 МБ).
- Сервер собирается из исходников в Docker (`botapi/Dockerfile`), чужие образы не используются.
- Сервер подключается к Telegram по `api_id` и `api_hash` приложения. Их нужно получить на [my.telegram.org](https://my.telegram.org) (раздел API development tools). Это не токен бота.
- Бот обращается к серверу по имени сервиса в docker-сети (`http://telegram-bot-api:8081/bot`), в `bot.py` для этого заданы `base_url` и `local_mode(True)`. Порт наружу не публикуется.
- В режиме `--local` присланные боту файлы сервер сохраняет на диск и отдает боту путь, а не содержимое. Поэтому у двух контейнеров общий том `botapi-data`, смонтированный по одному пути `/var/lib/telegram-bot-api`.

## Технологии

- Python 3.12, окружение conda (conda-forge), запуск в Docker
- `sentinelhub` (v3.11.5) - Catalog API и Process API Sentinel Hub (Copernicus Data Space)
- `geopy` (v2.4.1) - геокодирование через Nominatim (OSM)
- `python-telegram-bot` (v22.8) - диалоговый интерфейс и инлайн-кнопки
- `telegram-bot-api` (tdlib) - локальный Bot API сервер, сборка из исходников в Docker
- `rasterio` (v1.5.0), `shapely` (v2.1.2), `geopandas` (v1.2.0) - GeoTIFF, геометрии, векторизация, GeoPackage
- `numpy`, `scipy` - расчет индексов и классификации
- `matplotlib`, `Pillow` - картинки, шкалы и легенды
- `python-dotenv` (v1.2.4) - переменные окружения

Список зависимостей бота: `environment.yml`.

## Структура проекта

```
README.md
Dockerfile                # образ бота
docker-compose.yml        # два сервиса: бот и локальный Bot API сервер
.dockerignore
environment.yml           # зависимости бота (conda)
.env                      # ключи (не попадает ни в git, ни в образ)
botapi/
  Dockerfile              # сборка telegram-bot-api из исходников
src/
  bot.py                  # точка входа, регистрация хендлеров
  core/                   # config, scene (кэш сессии), error (исключения)
  services/               # геокодер, поиск в каталоге, запросы каналов, evalscript
  pipeline/               # pipeline.py: поиск снимка от локации до Scene
  analysis/               # cloud_cover, indices, composites, classification,
                          # vectorization, render, class_render, export, parse
  tg/                     # хендлеры Telegram, меню кнопок, тексты справки
```

## Настройка

Создать файл `.env` в корне проекта и добавить ключи (значения без кавычек, без пробелов вокруг `=`):
```env
BOT_TOKEN=ваш_токен_telegram
SH_CLIENT_ID=ваш_client_id_sentinel_hub
SH_CLIENT_SECRET=ваш_client_secret_sentinel_hub
TELEGRAM_API_ID=ваш_api_id_приложения_telegram
TELEGRAM_API_HASH=ваш_api_hash_приложения_telegram
```

`BOT_TOKEN` выдает @BotFather. `TELEGRAM_API_ID` и `TELEGRAM_API_HASH` создаются на my.telegram.org и нужны только локальному Bot API серверу (он читает их из переменных окружения сам).

## Запуск в Docker (рекомендуется)

Нужны установленные Docker и Docker Compose.

1. Клонировать репозиторий:
```bash
git clone https://github.com/xzbey/sentinel-tg-bot.git
cd sentinel-tg-bot
```

2. Получить `api_id` и `api_hash` для локального Bot API сервера: зайти на [my.telegram.org](https://my.telegram.org), открыть "API development tools" и создать приложение (название и короткое имя любые, платформа любая). Ключи привязаны к аккаунту, никому их не показывать и не коммитить.

3. Создать `.env` (см. раздел "Настройка"), включая `TELEGRAM_API_ID` и `TELEGRAM_API_HASH`.

4. Если бот раньше работал через облачный Bot API, один раз снять его с облачного сервера (иначе нет гарантии, что он получит все обновления). Сервер и бот при этом остановлены или еще не запущены, токен берется из `.env`:
```bash
curl "https://api.telegram.org/bot$(grep '^BOT_TOKEN=' .env | cut -d= -f2)/logOut"
```
Ответ должен быть `{"ok":true,"result":true}`. Если бот запущен в Docker, сначала `docker compose stop bot`. Для нового бота, который никогда не работал через облако, этот шаг не нужен.

5. Собрать образы и запустить оба контейнера (локальный Bot API сервер и бота) в фоне:
```bash
docker compose up -d --build
```
Первая сборка долгая: Bot API сервер компилируется из исходников и требует много памяти. На VPS с примерно 1 ГБ ОЗУ сборка выполнялась со swap 4 ГБ и внутри `tmux`, чтобы обрыв SSH не прервал ее.

6. Проверить, что все поднялось:
```bash
docker compose ps                               # оба контейнера Up
docker compose logs telegram-bot-api --tail 30
docker compose logs bot --tail 30
```
Затем написать боту `/start` в Telegram. Пустые логи у обоих контейнеров при старте нормальны: сервер по умолчанию пишет мало, у бота логирование отключено.

7. Следить за логами в реальном времени:
```bash
docker compose logs -f
```

`docker-compose.yml`:
```yaml
services:
  telegram-bot-api:
    build: ./botapi
    container_name: telegram-bot-api
    restart: unless-stopped
    env_file: .env
    command: ["telegram-bot-api", "--local", "-d", "/var/lib/telegram-bot-api"]
    volumes:
      - botapi-data:/var/lib/telegram-bot-api

  bot:
    build: .
    container_name: sentinel2bot
    restart: unless-stopped
    env_file: .env
    depends_on:
      - telegram-bot-api
    volumes:
      - botapi-data:/var/lib/telegram-bot-api

volumes:
  botapi-data:
```

Образ бота собирается на базе `mambaorg/micromamba`: зависимости ставятся из `environment.yml`, затем копируется код из `src/`.

## Запуск без Docker (conda)

Нужны два процесса: локальный Bot API сервер и сам бот. Бот настроен на адрес `http://telegram-bot-api:8081/bot` (имя сервиса в docker-сети). Вне Docker такое имя не разрешается, поэтому в `src/bot.py` в `base_url` нужно указать адрес сервера, например `http://127.0.0.1:8081/bot`. Бот и сервер должны работать на одной машине: в режиме `--local` сервер отдает боту путь к файлу на диске.

**1. Bot API сервер** (сборка из исходников, нужны OpenSSL, zlib, gperf, CMake 3.10+ и компилятор C++17):
```bash
apt install -y make git zlib1g-dev libssl-dev gperf cmake g++
git clone --recursive https://github.com/tdlib/telegram-bot-api.git
cd telegram-bot-api
mkdir build && cd build
cmake -DCMAKE_BUILD_TYPE=Release ..
cmake --build . --target install
```
Запуск (ключи с my.telegram.org, порт по умолчанию 8081):
```bash
export TELEGRAM_API_ID=ваш_api_id
export TELEGRAM_API_HASH=ваш_api_hash
telegram-bot-api --local -d /var/lib/telegram-bot-api
```
Если бот раньше работал через облачный Bot API, один раз выполнить `logOut` (см. шаг 4 раздела "Запуск в Docker").

**2. Бот:**
```bash
conda env create -f environment.yml
conda activate tgbot-env
cd src
python bot.py
```

`.env` может лежать в корне проекта или в `src/`: `python-dotenv` ищет его рядом с `bot.py` и в папках выше.

## Развертывание на сервере

Проект работает на VPS (Ubuntu 24.04) в Docker, два контейнера: `sentinel2bot` и `telegram-bot-api`. Порты открывать не нужно: бот и сервер общаются внутри docker-сети, а сервер сам обращается к Telegram.

**Автозапуск.** Дополнительный сервис `systemd` не нужен:
- `restart: unless-stopped` в `docker-compose.yml` поднимает контейнеры после сбоя и после перезагрузки сервера;
- служба Docker должна запускаться вместе с системой (`systemctl is-enabled docker`, при необходимости `systemctl enable docker`).

Если контейнеры были остановлены вручную (`docker compose stop` или `down`), после перезагрузки они сами не запустятся.

**Обновление:**
```bash
cd ~/sentinel-tg-bot
git pull
docker compose up -d --build
```

**Переход на локальный Bot API** (один раз). Бот должен быть снят с облачного сервера Telegram, иначе нет гарантии, что он получит все обновления. Порядок:
```bash
cd ~/sentinel-tg-bot
docker compose stop bot
curl "https://api.telegram.org/bot$(grep '^BOT_TOKEN=' .env | cut -d= -f2)/logOut"
docker compose up -d --build
```
Ответ на `logOut` должен быть `{"ok":true,"result":true}`. После этого бот некоторое время не сможет вернуться на облачный сервер с тем же токеном, поэтому выполнять только когда сервер готов к запуску.

**Проверка:**
```bash
docker compose ps                               # оба контейнера Up
docker compose logs telegram-bot-api --tail 30
docker compose logs bot --tail 30
```

**Миграция со старого сервиса.** Если бот раньше работал через `systemd`, перед запуском контейнера остановить старый сервис, иначе два экземпляра с одним токеном будут конфликтовать:
```bash
systemctl disable --now sentinel2bot
```

## Результаты тестирования

Поиск снимка и получение RGB тестировались на двух типах территорий за 4 сезона 2025-2026 гг.:

| Параметр | Мещерский парк | Район просп. Вернадского |
|----------|----------------|----------------------------|
| Тип территории | Лесопарк | Городская застройка |
| Разрешение | 10 м/пикс | 10 м/пикс |
| Облачность | ≤ 0.01% | ≤ 0.01% |
| Размер снимка | 685×652 пикс | 684×653 пикс |

Во всех запросах получены снимки с минимальной облачностью и высоким качеством.

## Возможные улучшения

- Сравнение двух периодов (детекция изменений).
- Пользовательские формулы индексов.
- Превью результата на карте по ссылке.
- Поддержка других коллекций (Sentinel-1, Sentinel-2 L1C, Landsat).
- Кэширование повторных запросов для экономии токенов Process API.

## Лицензия

Проект открыт для использования в образовательных и научных целях.

## Ссылки

- [GitHub репозиторий](https://github.com/xzbey/sentinel-tg-bot)
- [Бот в Telegram](https://t.me/sentinel2_geo_bot)
- [Документация Sentinel Hub](https://sentinelhub-py.readthedocs.io/)
- [Telegram Bot API сервер](https://github.com/tdlib/telegram-bot-api)

---

*Разработано в рамках курсовой работы по технологиям ДЗЗ, РТУ МИРЭА, 2026.*
