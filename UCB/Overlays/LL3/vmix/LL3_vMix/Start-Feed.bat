@echo off
rem Writes Feed\out\LL3_feed_tekken8.csv and LL3_feed_sf6.csv every 4 seconds. Leave this window open during the event.
cd /d "%~dp0Feed"
python LL3_vmix_feed.py
pause
