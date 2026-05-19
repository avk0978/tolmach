# Tolmach — Статус разработки

## Концепция
PDF переводчик SaaS на Claude API. Pay-per-use, без подписок.
Превью: 300 символов бесплатно. Оплата за полный перевод.

## Технологии
- Backend: Django 5 + DRF + Celery + Redis
- Translation: Claude API (Haiku — стандарт, Sonnet — качество)
- Payments: Stripe PaymentIntent (разовый)
- Frontend: Next.js (в работе)
- Deploy: Hetzner VPS (Docker)

## Языки
RU, UA, EN, IT, DE, FR, TR, ES

## Цены
- €10 за 1 млн символов (PRICE_PER_MILLION_CHARS = 1000 центов)
- Минимум €0.50
- Себестоимость Claude Haiku: ~$1.80/млн → маржа ~80%

## Флоу
```
POST /api/jobs/upload/
  → analyze_job (Celery): extract text, translate 300 chars preview, calculate price
  → status: PENDING_PAYMENT

GET /api/jobs/{id}/
  → возвращает: char_count, page_count, preview_text, price_cents

POST /api/billing/pay/{id}/
  → создаёт Stripe PaymentIntent → возвращает client_secret

[Stripe webhook: payment_intent.succeeded]
  → translate_job (Celery): full translation → build DOCX
  → status: DONE

GET /api/jobs/{id}/download/
  → скачать результат
```

## Структура проекта
```
D:\AVK\Tolmach\
├── .env.example
└── backend/
    ├── manage.py
    ├── requirements.txt
    ├── tolmach/          Django проект (settings, urls, celery)
    ├── core/             claude.py, extractor.py, builder.py
    ├── jobs/             models, views, serializers, tasks, urls
    └── billing/          Stripe views, urls
```

## Статус задач

- [x] Структура проекта
- [x] Django settings + Celery конфиг
- [x] TranslationJob модель (8 статусов)
- [x] Claude API интеграция (Haiku + Sonnet)
- [x] PDF экстрактор (нативный + OCR)
- [x] DOCX builder
- [x] Celery задачи (analyze_job, translate_job)
- [x] Stripe PaymentIntent + Webhook
- [x] REST API эндпоинты
- [x] Next.js frontend (TypeScript, Tailwind, Stripe Elements, polling)
- [ ] Docker + docker-compose.yml
- [ ] Деплой на Hetzner
- [ ] .env заполнен боевыми ключами

## API эндпоинты
| Метод | URL | Действие |
|-------|-----|---------|
| POST | /api/jobs/upload/ | Загрузить PDF |
| GET | /api/jobs/{id}/ | Статус + превью + цена |
| GET | /api/jobs/{id}/download/ | Скачать результат |
| POST | /api/billing/pay/{id}/ | Создать Stripe PaymentIntent |
| POST | /api/billing/webhook/ | Stripe webhook |

## Структура фронтенда
```
frontend/
├── app/
│   ├── page.tsx              Главная — drag&drop загрузка, выбор языков/формата
│   └── job/[id]/page.tsx     Статус задания — polling + превью + Stripe + скачать
├── components/
│   ├── UploadForm.tsx        Форма загрузки с drag&drop
│   ├── PaymentForm.tsx       Stripe Elements (встроенная оплата)
│   └── StatusBadge.tsx       Бейдж статуса (8 состояний)
└── lib/
    ├── types.ts              Типы Job, LANGUAGES
    └── api.ts                uploadJob, getJob, createPaymentIntent
```

## Следующие шаги
1. docker-compose.yml (django + celery + redis + nginx)
2. Деплой на Hetzner VPS
