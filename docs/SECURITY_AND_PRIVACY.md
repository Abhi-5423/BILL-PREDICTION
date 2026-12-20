# Security and privacy notes

- API and development web servers bind to localhost by default.
- Local password protection is optional. Passwords are salted and derived with PBKDF2-HMAC-SHA256 (600,000 rounds); bearer tokens are HMAC signed and expire after 12 hours.
- Tokens stay in browser session storage. The signing key and SQLite data stay in the local database directory.
- JSON backups contain household consumption data; keep them private.
- OCR runs in the browser. Tesseract downloads its open-source language data when needed.
- Offline records stay in browser local storage until sent to the local API.
- For a network deployment, configure HTTPS, CORS, backups, secret storage, rate limiting, account recovery, and a multi-user authorization model before exposing the service.
