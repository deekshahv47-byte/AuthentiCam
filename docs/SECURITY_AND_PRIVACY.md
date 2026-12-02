# Security, privacy and deployment checklist

## Current demo controls
- Image uploads are limited to 20 MB and 30 megapixels.
- Video uploads are limited to 200 MB and a maximum of 24 sampled frames.
- Uploads are decoded locally; original image/video bytes are not stored in the scan database.
- SQLite stores scan summaries, hashes and metadata; the user can delete one or all records.
- EXIF metadata may contain sensitive device/time/location details. Do not publish reports containing sensitive EXIF fields without reviewing them.
- The model checkpoint is fetched from a pinned Hugging Face repository revision.

## Before public deployment
- Add user authentication and role-based access controls.
- Use HTTPS and secure reverse-proxy configuration.
- Add per-user quotas, request timeouts and rate limits.
- Use isolated temporary storage and cleanup jobs.
- Set retention periods and user-consent language.
- Avoid retaining GPS EXIF fields unless explicitly needed and consented to.
- Store secrets in deployment environment variables, never in Git.
- Add structured logs without recording raw media or sensitive EXIF values.
- Add dependency scanning, container scanning and regular model/data review.
- Obtain legal review of model and dataset terms before commercial use.

## Deployment warning
This repository is a portfolio/research prototype. Do not deploy it as a public forensic service without the controls above.
