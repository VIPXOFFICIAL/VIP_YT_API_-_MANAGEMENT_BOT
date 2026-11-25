# PRD.md — Product Requirements Document
**Project:** VIP_X_OFFICIAL YouTube Download API + Telegram Bot  
**Owner / Creator / Developer:** @VIP_X_OFFICIAL  
**Version:** 2.0.0  
**Last Updated:** 2026-11-25

## What We Are Building
A complete self-hosted YouTube download system consisting of:
1. Fast Flask-based REST API for YouTube audio (M4A) and video (MP4) downloads
2. Telegram Bot for API key management, plans, payments (UPI), admin & owner controls
3. Cloudflare WARP proxy integration + PO Token support for reliability
4. SQLite-based usage tracking, daily limits, and key expiry

## For Whom
- Self-hosters who want private YouTube download API
- Telegram community owners selling/giving API keys
- Developers needing a ready-to-deploy YouTube download backend

## Goals
- Reliable YouTube downloads via yt-dlp + WARP + cookies + PO tokens
- Secure API key system with daily limits & plans
- Easy Telegram bot for users to get free/paid keys
- Full auto-restart, systemd, and monitoring support
- Clean, branded, production-ready repository for GitHub

## Non-Goals
- No web frontend dashboard (API + Bot only)
- No multi-server clustering
- No payment gateway beyond UPI QR
- No non-YouTube platforms

## User Stories
- As a user I can get a free key from the Telegram bot
- As a user I can buy higher plans via UPI
- As an admin I can generate/revoke keys
- As the owner I can control everything
- As a developer I can call the API with a key and get audio/video

## Success Metrics
- API responds in < 6s for fresh downloads, < 0.1s cached
- Bot handles key generation and payment flow without crash
- Repository is fully documented and ready to `git clone` + run
