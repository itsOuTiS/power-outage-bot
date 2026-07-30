# Telegram Power Outage Bot

A Telegram bot that allows users to search electricity outage schedules by address.

## Features

- Upload outage schedule PDF (Admin only)
- Automatically extract text from PDF
- Search by address
- Delete all schedules
- Persian text normalization
- Fast keyword search

## Commands

/admin upload PDF

```
/upload
```

Delete schedules

```
/delete
```

Start bot

```
/start
```

## Installation

```bash
git clone https://github.com/USERNAME/power-outage-bot.git

cd power-outage-bot

pip install -r requirements.txt
```

Run

```bash
export BOT_TOKEN=YOUR_TOKEN
python bot.py
```