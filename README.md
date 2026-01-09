# My Homelab Services

This repository contains the configuration for my personal homelab services managed with Docker Compose.

## Services

*   system-monitor: Monitors system stats and sends reports to Telegram.
*   qbittorrent: Torrent client.
*   discord-bot: Sends messages when users appear/leave voice channels.

## Setup

1.  Clone the repository: `git clone <URL_TO_THIS_REPO>`
2.  Navigate to the directory: `cd home-services` (or the name you gave it)
3.  Copy the example environment file: `cp .env.example .env`
4.  Edit `.env` and add your specific values (tokens, passwords, etc.).
5.  Make sure Docker and Docker Compose are installed.
6.  Start the services: `docker compose up -d`

## Notes

*   Ensure named volumes (like `qbstats`) are handled correctly if recreating the setup.