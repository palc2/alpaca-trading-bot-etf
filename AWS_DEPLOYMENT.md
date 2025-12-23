# AWS Deployment Guide

This guide will help you deploy your Alpaca Trading Bot to AWS Lambda with automated scheduling.

## Architecture Overview

- **AWS Lambda**: Serverless functions for trading bot execution
- **EventBridge (CloudWatch Events)**: Scheduled triggers
- **S3**: State storage (replaces local JSON file)
- **Secrets Manager**: Secure storage of API credentials
- **CloudFormation**: Infrastructure as code

## Prerequisites

1. **AWS Account** with appropriate permissions
2. **AWS CLI** installed and configured
   ```bash
   aws configure
   ```
3. **Python 3.11** (for local testing)
4. **Alpaca API Credentials** (API Key and Secret Key)

## Quick Deployment

### Option 1: Using PowerShell (Windows)

```powershell
# Set your Alpaca credentials
$env:ALPACA_API_KEY = "your_api_key"
$env:ALPACA_SECRET_KEY = "your_secret_key"
$env:ALPACA_BASE_URL = "https://api.alpaca.markets"  # or paper-api for testing

# Deploy
.\deploy_aws.ps1
```

### Option 2: Using Bash (Linux/Mac)

```bash
# Set your Alpaca credentials
export ALPACA_API_KEY="your_api_key"
export ALPACA_SECRET_KEY="your_secret_key"
export ALPACA_BASE_URL="https://api.alpaca.markets"  # or paper-api for testing

# Deploy
chmod +x deploy_aws.sh
./deploy_aws.sh
```

### Option 3: Manual Deployment

1. **Create deployment package:**
   ```bash
   mkdir deploy_package
   cp trading_bot_aws.py deploy_package/
   cp friday_trade_aws.py deploy_package/
   pip install -r requirements_aws.txt -t deploy_package/
   cd deploy_package
   zip -r ../deployment.zip .
   cd ..
   ```

2. **Deploy CloudFormation stack:**
   ```bash
   aws cloudformation deploy \
     --template-file cloudformation.yaml \
     --stack-name alpaca-trading-bot \
     --parameter-overrides \
       AlpacaApiKey="your_api_key" \
       AlpacaSecretKey="your_secret_key" \
       AlpacaBaseUrl="https://api.alpaca.markets" \
     --capabilities CAPABILITY_NAMED_IAM
   ```

3. **Update Lambda function code:**
   ```bash
   aws lambda update-function-code \
     --function-name alpaca-trading-bot \
     --zip-file fileb://deployment.zip
   
   aws lambda update-function-code \
     --function-name alpaca-friday-trade \
     --zip-file fileb://deployment.zip
   ```

## Configuration

### Environment Variables

The CloudFormation template sets up:
- `ALPACA_API_KEY`: From Secrets Manager
- `ALPACA_SECRET_KEY`: From Secrets Manager
- `ALPACA_BASE_URL`: From Secrets Manager
- `S3_STATE_BUCKET`: S3 bucket for state storage
- `ACCOUNT_CASH_PERCENTAGE`: 0.95 (95% of cash per purchase)

### Scheduling

1. **Regular Trading Bot**: Runs every 5 minutes
   - Checks market conditions
   - Executes trades based on your 4 trading rules
   - Only trades during market hours (bot checks internally)

2. **Friday Trade**: Runs at 3:45 PM ET on Fridays
   - Executes ~$500 per symbol
   - One-time execution before market close

**Note**: The Friday schedule uses UTC time. Adjust the cron expression in `cloudformation.yaml`:
- Current: `cron(45 15 ? * FRI *)` (3:45 PM ET = 15:45 UTC-5)
- Adjust based on your timezone

## Monitoring

### View Lambda Logs

```bash
# Trading bot logs
aws logs tail /aws/lambda/alpaca-trading-bot --follow

# Friday trade logs
aws logs tail /aws/lambda/alpaca-friday-trade --follow
```

### Check CloudWatch Metrics

1. Go to AWS Console → CloudWatch → Metrics
2. Select "Lambda" namespace
3. View function invocations, errors, duration

### Test Functions Manually

```bash
# Test regular trading bot
aws lambda invoke \
  --function-name alpaca-trading-bot \
  --payload '{}' \
  response.json

# Test Friday trade
aws lambda invoke \
  --function-name alpaca-friday-trade \
  --payload '{}' \
  response.json
```

## State Management

The bot stores its state in S3 instead of a local file:
- **Bucket**: Created automatically by CloudFormation
- **Key**: `trading_state.json`
- **Location**: `s3://alpaca-trading-bot-state-<account-id>/trading_state.json`

You can view/backup the state:
```bash
aws s3 cp s3://alpaca-trading-bot-state-<account-id>/trading_state.json state_backup.json
```

## Cost Estimation

- **Lambda**: Free tier includes 1M requests/month, 400,000 GB-seconds
- **EventBridge**: $1.00 per million events (scheduled rules)
- **S3**: ~$0.023 per GB/month (minimal storage)
- **Secrets Manager**: $0.40 per secret per month

**Estimated monthly cost**: < $5 for typical usage

## Troubleshooting

### Lambda Function Errors

1. **Check logs:**
   ```bash
   aws logs tail /aws/lambda/alpaca-trading-bot --follow
   ```

2. **Common issues:**
   - **Missing credentials**: Check Secrets Manager
   - **S3 permissions**: Verify IAM role has S3 access
   - **Timeout**: Increase Lambda timeout in CloudFormation
   - **Memory**: Increase if needed (default 256 MB)

### Update Code

After making changes to `trading_bot_aws.py` or `friday_trade_aws.py`:

```bash
# Recreate deployment package
mkdir deploy_package
cp trading_bot_aws.py deploy_package/
cp friday_trade_aws.py deploy_package/
pip install -r requirements_aws.txt -t deploy_package/
cd deploy_package
zip -r ../deployment.zip .
cd ..

# Update Lambda
aws lambda update-function-code \
  --function-name alpaca-trading-bot \
  --zip-file fileb://deployment.zip
```

### Disable Scheduling

To temporarily disable the bot:

```bash
# Disable EventBridge rules
aws events disable-rule --name alpaca-trading-bot-schedule
aws events disable-rule --name alpaca-friday-trade-schedule

# Re-enable later
aws events enable-rule --name alpaca-trading-bot-schedule
aws events enable-rule --name alpaca-friday-trade-schedule
```

## Security Best Practices

1. **Never commit credentials** - Use Secrets Manager
2. **Use IAM roles** - Least privilege access
3. **Enable CloudTrail** - Audit API calls
4. **Monitor costs** - Set up billing alerts
5. **Test in paper trading** - Before going live

## Cleanup

To remove all resources:

```bash
aws cloudformation delete-stack --stack-name alpaca-trading-bot

# Wait for deletion, then manually delete:
# - S3 bucket (if not empty)
# - Secrets Manager secret (if desired)
```

## Support

- AWS Lambda Documentation: https://docs.aws.amazon.com/lambda/
- Alpaca API Documentation: https://docs.alpaca.markets/
- CloudFormation Documentation: https://docs.aws.amazon.com/cloudformation/

