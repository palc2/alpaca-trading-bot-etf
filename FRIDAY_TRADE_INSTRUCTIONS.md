# Friday Trade - One-Time Execution Instructions

## Important: This is a ONE-TIME trade only!

This Friday's trade is to make up for missing the third Friday trade last week. It should **NOT** be scheduled as a recurring job.

## Option 1: Run Locally (Recommended for One-Time)

Simply run the script manually this Friday before market close:

```powershell
python friday_trade.py
```

This will execute ~$500 purchases for each of the 5 symbols (RSP, IWY, SPMO, PFF, VNQ).

## Option 2: Deploy to AWS (If You Want Cloud Execution)

If you deploy to AWS, the CloudFormation template includes a **one-time schedule** for this Friday only (Dec 22, 2025 at 3:45 PM ET).

**After it runs, you MUST disable the schedule:**

```powershell
aws events disable-rule --name alpaca-friday-trade-schedule
```

Or delete it entirely:

```powershell
aws events delete-rule --name alpaca-friday-trade-schedule
```

## Why Not Recurring?

The regular trading bot already handles Rule 2 (third Friday purchases) automatically. This Friday trade is a **one-time catch-up** for missing last week's trade.

The scheduled trading bot (`trading_bot_aws.py`) will handle all future third Friday purchases according to Rule 2.

## Verification

After running, verify trades in your Alpaca dashboard:
- Check that orders were placed for all 5 symbols
- Verify order fills
- Confirm total cost is approximately $2,500 ($500 × 5)

