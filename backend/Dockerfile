FROM python:3.12-slim

RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-ukr \
    tesseract-ocr-rus \
    libgl1 \
    libgomp1 \
    fonts-dejavu-core \
    fonts-dejavu-extra \
    wget \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /usr/share/fonts/opentype/stix2 \
    && wget -q -O /tmp/stix2.zip "https://mirrors.ctan.org/fonts/stix2-otf.zip" \
    && python3 -c "\
import zipfile, shutil, os; \
z = zipfile.ZipFile('/tmp/stix2.zip'); \
names = ['STIXTwoText-Regular.otf','STIXTwoText-Bold.otf','STIXTwoText-Italic.otf','STIXTwoText-BoldItalic.otf']; \
[z.extract('stix2-otf/'+n, '/tmp/stix2') for n in names]; \
[shutil.move('/tmp/stix2/stix2-otf/'+n, '/usr/share/fonts/opentype/stix2/'+n) for n in names]" \
    && rm -rf /tmp/stix2.zip /tmp/stix2

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "tolmach.wsgi:application", "--bind", "0.0.0.0:8001", "--workers", "2", "--timeout", "300"]
