# Alpaca Trading Bot

An automated trading bot that implements a monthly trading strategy based on RSP (S&P 500 Equal Weight Index) price movements. The bot automatically purchases five ETFs (RSP, IWY, SPMO, PFF, VNQ) according to specific rules and rebalances the portfolio annually in August.

## 🚀 Quick Links

- **[AWS Deployment Guide](AWS_DEPLOYMENT.md)** - Deploy to AWS Lambda for automated scheduling
- **[Quick Start Guide](QUICKSTART.md)** - Get started in 5 minutes
- **[Friday Trade Script](friday_trade.py)** - One-time Friday trade execution

## Trading Strategy

The bot implements the following trading rules:

1. **First Monthly Purchase**: Triggered when RSP declines -1% for the first time that month.
2. **Fallback Purchase**: If condition 1 is not met, the first purchase occurs before market close on the third Friday of the month.
3. **Second Monthly Purchase**: If RSP declines -5% during the month AND conditions 1 or 2 have been met, a second purchase is triggered.
4. **Maximum Purchases**: Up to three purchases per month, with each purchase equally allocated across all five ETFs.
5. **Annual Rebalancing**: The portfolio is rebalanced to equal distribution every August.

## Prerequisites

- Python 3.8 or higher
- An Alpaca account (free for personal use)
- Alpaca API credentials (API Key and Secret Key)

## Alpaca API Confirmation

✅ **Yes, Alpaca is free for personal use!** Alpaca offers commission-free trading for self-directed individual cash brokerage accounts that trade U.S.-listed securities through their API. This makes it perfect for personal automated trading.

✅ **Yes, Alpaca supports automated trading!** Alpaca provides a comprehensive Trading API that allows you to:
- Place buy/sell orders programmatically
- Monitor account status and positions
- Access real-time and historical market data
- Use paper trading for testing (free, real-time simulation)

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Alpaca API Credentials

1. Sign up for a free Alpaca account at [https://alpaca.markets](https://alpaca.markets)
2. Log in to your account
3. Navigate to **Paper Trading** dashboard (recommended for testing): [https://app.alpaca.markets/paper/dashboard/overview](https://app.alpaca.markets/paper/dashboard/overview)
4. Generate API keys:
   - Go to **Your API Keys** section
   - Click **Generate New Key**
   - Copy your **API Key ID** and **Secret Key**

### 3. Configure Environment Variables

Create a `.env` file in the project root:

```bash
# Copy the example file
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
# Paper Trading (recommended for testing)
ALPACA_API_KEY=your_paper_api_key_here
ALPACA_SECRET_KEY=your_paper_secret_key_here
ALPACA_BASE_URL=https://paper-api.alpaca.markets

# Trading Configuration
ACCOUNT_CASH_PERCENTAGE=0.95  # Use 95% of available cash for each purchase
LOG_LEVEL=INFO
```

**Important**: Start with **Paper Trading** to test your bot without risking real money!

### 4. Test the Bot

Run the bot manually to test:

```bash
python trading_bot.py
```

The bot will:
- Check if the market is open
- Monitor RSP price movements
- Execute trades according to the strategy rules
- Log all activities to `trading_bot.log`

## Deployment Options

### Option 1: Run with Scheduler (Recommended)

Use the included scheduler script to run the bot automatically:

```bash
python scheduler.py
```

This will run the bot:
- Every 5 minutes during the day
- At market open (9:30 AM ET)
- Before market close (3:45 PM ET)

The bot itself checks if the market is open, so it's safe to run frequently.

### Option 2: Cron Job / Scheduled Task

#### Linux/Mac (Cron)

Add to your crontab (`crontab -e`):

```cron
# Run every 5 minutes during market hours (9:30 AM - 4:00 PM ET, Mon-Fri)
*/5 9-16 * * 1-5 cd /path/to/alpaca-trading && /usr/bin/python3 trading_bot.py >> logs/cron.log 2>&1
```

#### Windows (Task Scheduler)

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger: Daily at 9:30 AM, repeat every 5 minutes
4. Action: Start a program
5. Program: `python`
6. Arguments: `C:\path\to\alpaca-trading\trading_bot.py`
7. Start in: `C:\path\to\alpaca-trading`

### Option 3: Cloud Deployment

#### AWS Lambda / Google Cloud Functions

You can deploy the bot as a serverless function that runs on a schedule. The bot is stateless (uses file-based state), so you'll need to:
- Use cloud storage (S3, Cloud Storage) for the state file
- Set up a CloudWatch/Cloud Scheduler trigger

#### Heroku / Railway / Render

Deploy as a background worker:
1. Create a `Procfile`:
   ```
   worker: python scheduler.py
   ```
2. Deploy and scale the worker dyno

#### Alpaca's Cloud Deployment (Future)

Alpaca is working on cloud deployment options. Check their documentation for updates.

## Switching to Live Trading

**⚠️ WARNING: Only switch to live trading after thorough testing in paper trading!**

1. Update your `.env` file:
   ```env
   ALPACA_API_KEY=your_live_api_key_here
   ALPACA_SECRET_KEY=your_live_secret_key_here
   ALPACA_BASE_URL=https://api.alpaca.markets
   ```

2. Get your live API keys from: [https://app.alpaca.markets/dashboard/overview](https://app.alpaca.markets/dashboard/overview)

3. Test with a small amount first!

## Monitoring

- **Logs**: Check `trading_bot.log` for detailed execution logs
- **State**: Check `trading_state.json` for current bot state
- **Alpaca Dashboard**: Monitor your account at [https://app.alpaca.markets](https://app.alpaca.markets)

## File Structure

```
alpaca-trading/
├── trading_bot.py          # Main trading bot implementation
├── scheduler.py             # Scheduler for automated execution
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (create this)
├── .env.example            # Example environment file
├── .gitignore              # Git ignore file
├── README.md               # This file
├── trading_bot.log         # Execution logs (generated)
└── trading_state.json      # Bot state file (generated)
```

## How It Works

1. **Monthly Reset**: At the start of each month, the bot resets its tracking state
2. **RSP Monitoring**: The bot tracks RSP's price from the start of the month
3. **Condition Checking**: The bot checks trading conditions periodically:
   - RSP -1% decline (first purchase)
   - Third Friday of month (fallback first purchase)
   - RSP -5% decline (second/third purchase)
4. **Trade Execution**: When conditions are met, the bot:
   - Calculates equal allocation across 5 ETFs
   - Places market buy orders
   - Updates state to prevent duplicate purchases
5. **Rebalancing**: In August, the bot rebalances all positions to equal distribution

## Troubleshooting

### Bot not executing trades
- Check if market is open (bot only trades during market hours)
- Verify API credentials in `.env`
- Check `trading_bot.log` for errors
- Ensure sufficient cash in account

### State file issues
- Delete `trading_state.json` to reset (will start fresh next month)
- Check file permissions

### API errors
- Verify API keys are correct
- Check Alpaca API status: [https://status.alpaca.markets](https://status.alpaca.markets)
- Ensure you're using the correct base URL (paper vs live)

## Security Notes

- **Never commit your `.env` file** - it contains sensitive API keys
- Use paper trading for testing
- Start with small amounts when going live
- Monitor your bot regularly
- Review logs for unexpected behavior

## Support

- Alpaca API Documentation: [https://docs.alpaca.markets](https://docs.alpaca.markets)
- Alpaca Support: [https://alpaca.markets/support](https://alpaca.markets/support)
- Python Alpaca SDK: [https://github.com/alpacahq/alpaca-trade-api-python](https://github.com/alpacahq/alpaca-trade-api-python)

## License

This project is provided as-is for personal use. Use at your own risk.

