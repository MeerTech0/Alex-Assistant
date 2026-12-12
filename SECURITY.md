# Security Policy

## Supported version

Security and reliability fixes target the latest `1.x` release. Download only from the official website or this repository's **Releases** page and compare the SHA-256 checksum.

## Reporting a vulnerability

Please use GitHub's **Private vulnerability reporting** (Security → Report a vulnerability) when available. Otherwise open a minimal public issue asking for a private contact route without technical exploitation details.

**Never include** a Groq API key, `credentials.bin`, private chats, microphone recordings, Windows credentials or personal data in an issue. Alex diagnostics intentionally report only whether a key is configured, never its value.

## Credential safety

Alex uses a bring-your-own-key model. Keys are encrypted with Windows DPAPI for the current Windows user. If you accidentally expose a key, revoke it immediately in [Groq Console](https://console.groq.com/keys); editing it out of source later does not make the old key safe again.

## Local command boundary

Alex has no arbitrary shell-command intent. Power actions require confirmation, use a fixed Windows executable with fixed arguments, and include a 30-second cancellation window. Website navigation accepts only known sites and valid HTTP(S) URLs.
