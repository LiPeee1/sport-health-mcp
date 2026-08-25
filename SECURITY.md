# Security Policy

## Sensitive data

Huawei Health exports contain health records, precise timestamps, device data, and GPS tracks.
Do not attach personal exports, generated reports, environment caches, logs, screenshots, or
configuration files to public issues.

Before sharing a reproduction, replace all personal values with synthetic data and remove:

- names, account identifiers, and device identifiers;
- precise dates and timestamps;
- latitude, longitude, and route images;
- heart rate, sleep, HRV, stress, and SpO2 measurements;
- local usernames, absolute paths, tokens, and environment variables.

## Reporting a vulnerability

Do not open a public issue for a vulnerability that could expose health or location data. Use the
repository's private security advisory feature. Include the affected version, impact, and minimal
synthetic reproduction. Do not include real user data.

## Supported versions

Until the first stable release, security fixes are applied to the latest version on the default
branch only.
