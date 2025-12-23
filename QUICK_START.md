# Quick Start - Deploy to AWS

## Step 1: Navigate to Project Directory

Open PowerShell and navigate to your project:

```powershell
cd C:\Users\haige\Documents\AI-projects\alpaca-trading
```

---

## Step 2: Set Your Alpaca Credentials

```powershell
# For paper trading (recommended for testing)
$env:ALPACA_API_KEY = "your_paper_api_key"
$env:ALPACA_SECRET_KEY = "your_paper_secret_key"
$env:ALPACA_BASE_URL = "https://paper-api.alpaca.markets"

# For live trading (only when ready!)
# $env:ALPACA_BASE_URL = "https://api.alpaca.markets"
```

---

## Step 3: Deploy

```powershell
.\deploy_aws.ps1
```

---

## Common Issues

**"Script not found"**
- Make sure you're in the project directory: `cd C:\Users\haige\Documents\AI-projects\alpaca-trading`
- Check the file exists: `Test-Path .\deploy_aws.ps1`

**"AWS CLI not found"**
- AWS CLI is already in your PATH, so restart PowerShell if needed
- Or the script will auto-add it

**"Execution Policy Error"**
- Run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
- Then try again

---

## After Deployment

Check deployment status:
```powershell
aws cloudformation describe-stacks --stack-name alpaca-trading-bot
```

View logs:
```powershell
aws logs tail /aws/lambda/alpaca-trading-bot --follow
```

