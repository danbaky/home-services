#!/bin/bash
cd ~/homelab
docker compose down
docker compose --env-file .env up -d --build --force-recreate