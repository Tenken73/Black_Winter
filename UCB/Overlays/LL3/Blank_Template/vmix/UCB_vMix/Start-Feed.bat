@echo off
rem Writes Feed\out\UCB_feed_tekken8.csv and UCB_feed_sf6.csv every 4 seconds. Leave this window open during the event.
cd /d "%~dp0Feed"
python UCB_vmix_feed.py
pause
