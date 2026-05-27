FROM python:3.12-slim

RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-ukr \
    tesseract-ocr-rus \
    libgl1 \
    libgomp1 \
    fonts-dejavu-core \
    wget \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /usr/share/fonts/truetype/stix2 \
    && wget -q -O /usr/share/fonts/truetype/stix2/STIXTwoText-Regular.ttf \
       "https://raw.githubusercontent.com/stipub/stixfonts/master/fonts/static_ttf/STIXTwoText-Regular.ttf" \
    && wget -q -O /usr/share/fonts/truetype/stix2/STIXTwoText-Bold.ttf \
       "https://raw.githubusercontent.com/stipub/stixfonts/master/fonts/static_ttf/STIXTwoText-Bold.ttf" \
    && wget -q -O /usr/share/fonts/truetype/stix2/STIXTwoText-Italic.ttf \
       "https://raw.githubusercontent.com/stipub/stixfonts/master/fonts/static_ttf/STIXTwoText-Italic.ttf" \
    && wget -q -O /usr/share/fonts/truetype/stix2/STIXTwoText-BoldItalic.ttf \
       "https://raw.githubusercontent.com/stipub/stixfonts/master/fonts/static_ttf/STIXTwoText-BoldItalic.ttf"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "tolmach.wsgi:application", "--bind", "0.0.0.0:8001", "--workers", "2", "--timeout", "300"]
