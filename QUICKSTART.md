# Quick Start Guide

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Set Up Alpaca Account

1. Go to [https://alpaca.markets](https://alpaca.markets) and sign up
2. Navigate to Paper Trading: [https://app.alpaca.markets/paper/dashboard/overview](https://app.alpaca.markets/paper/dashboard/overview)
3. Generate API keys (API Key ID and Secret Key)

## Step 3: Configure Environment

**Option A: Use the setup script (recommended)**
```bash
python setup_env.py
```

**Option B: Manual setup**
1. Copy `ENV_TEMPLATE.txt` to `.env`
2. Edit `.env` and add your API credentials

## Step 4: Test the Bot

```bash
python trading_bot.py
```

Check the output and `trading_bot.log` to verify it's working.

## Step 5: Deploy

**Option A: Run scheduler locally**
```bash
python scheduler.py
```

**Option B: Set up cron/scheduled task**
- See README.md for detailed instructions

## Important Notes

- ✅ **Start with Paper Trading** - it's free and uses real market data
- ✅ The bot only trades during market hours (9:30 AM - 4:00 PM ET, Mon-Fri)
- ✅ Check `trading_bot.log` for detailed execution logs
- ✅ Monitor your Alpaca dashboard regularly

## Troubleshooting

- **"API key not found"**: Check your `.env` file exists and has correct credentials
- **"Market is closed"**: Normal - bot only runs during market hours
- **No trades executed**: Check if conditions are met (RSP price movements, third Friday, etc.)

For more details, see `README.md`.

