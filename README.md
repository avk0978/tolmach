# Tolmach — AI-Powered Document Translation Service

> Live: **[tolmach.kv.in.ua](https://tolmach.kv.in.ua)**

Tolmach is a full-stack SaaS that translates PDF documents, plain text, and photos using the Claude AI API. Users upload a file, get a 300-character preview for free, then pay only for the full translation.

Built entirely with **Claude Code** (Anthropic's AI coding agent) as a portfolio and real-world production project.

---

## What it does

| Input | Output | How |
|-------|--------|-----|
| PDF (native text) | Translated PDF, layout preserved | In-place block replacement via PyMuPDF |
| PDF (scanned / handwritten) | Translated PDF | Claude Vision OCR → ReportLab rebuild |
| Photo (JPG/PNG) | Translated PDF | Image → PDF → same pipeline |
| Plain text / email | Translated text inline | Direct Claude API call |

**Free tier:** 300-char preview for PDFs; up to 5,000 chars for plain text (Haiku model).  
**Paid tier:** Full document translation (Sonnet model), processed in the background via Celery.

---

## Tech Stack

**Backend**
- Python / Django REST Framework
- Celery + Redis (async translation jobs)
- PostgreSQL
- PyMuPDF (fitz) — PDF parsing, in-place text replacement, image→PDF conversion
- ReportLab — building new PDFs for scanned documents
- Claude API — translation, OCR, preview generation

**Frontend**
- Next.js 16 (App Router, TypeScript)
- Tailwind CSS 4
- i18n — 8 languages (UA, RU, EN, DE, FR, IT, TR, ES), no external library

**Infrastructure**
- Docker Compose on Hetzner VPS
- Nginx reverse proxy
- WayForPay payment integration

---

## AI Integration Details

Claude API is used at three points in the pipeline:

```
1. Preview (Haiku)
   Upload → extract text → translate first 300 chars → show to user

2. OCR (Haiku + Vision)
   Scanned PDF or photo → render page as JPEG → Claude Vision → extracted text

3. Full translation (Haiku / Sonnet)
   Paid job → translate all blocks → rebuild PDF with preserved layout
```

Model selection is cost-aware:
- **Haiku** — free preview, OCR, short text (fast, cheap)
- **Sonnet** — full paid translation (higher quality)

Promo codes support percentage discounts and 100% free passes.

---

## Key Engineering Challenges

- **Layout preservation** — translated text must fit in the original bounding boxes; blocks expand vertically, pages overflow to new pages when needed
- **Mixed content** — pages with formulas, images, and text handled per-block
- **Large phone photos** — images are downscaled to ≤1600px and sent as JPEG to stay within Claude API's 5MB limit
- **Async job pipeline** — upload → analyze → payment → translate → download, with polling and progress UI

---

## Built with Claude Code

This project was developed end-to-end using **Claude Code** — Anthropic's AI agent for software engineering. Claude Code wrote, debugged, and deployed all backend and frontend code across multiple sessions, including:

- Designing the PDF layout preservation algorithm
- Implementing the Celery job pipeline
- Building the Next.js frontend with i18n
- Integrating WayForPay payment flow
- Debugging production issues from server logs in real time

> This is a practical example of AI-assisted full-stack development — from architecture decisions to production deployment.

---

## Project Structure

```
backend/
  core/
    claude.py      # Claude API calls: translation, OCR, preview
    builder.py     # PDF reconstruction (in-place + from scratch)
    extractor.py   # Text and block extraction from PDFs
  jobs/            # Django app: job lifecycle, Celery tasks, REST API
  billing/         # Promo codes, WayForPay webhook

frontend/
  app/             # Next.js App Router pages
  components/      # UploadForm, PaymentForm, TextTranslateForm, PhotoUploadForm
  lib/
    i18n.ts        # 8-language translations
    api.ts         # API client
```

---

## Running locally

```bash
cp .env.example .env  # add ANTHROPIC_API_KEY and DB credentials
docker compose up -d
```

---

*Developed by [avk0978](https://github.com/avk0978) · Powered by [Claude](https://anthropic.com)*
