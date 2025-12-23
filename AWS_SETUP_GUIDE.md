# AWS Deployment Guide - Step by Step

## Prerequisites Checklist

Before starting, make sure you have:

- [x] AWS Account (you mentioned you have one)
- [x] AWS CLI installed and configured
- [x] Python 3.11+ installed locally
- [x] Alpaca API credentials ready
- [ ] Basic understanding of AWS services

---

## Step 1: Install and Configure AWS CLI

### Windows (PowerShell)

1. **Download AWS CLI**:
   - Go to: https://aws.amazon.com/cli/
   - Download the Windows installer (MSI)
   - Run the installer

2. **Verify Installation**:
   ```powershell
   aws --version
   ```

3. **Configure AWS Credentials**:
   ```powershell
   aws configure
   ```
   
   You'll be prompted for:
   - **AWS Access Key ID**: Get from AWS Console → IAM → Users → Your User → Security Credentials
   - **AWS Secret Access Key**: Same location (create new if needed)
   - **Default region**: `us-east-1` (recommended, cheapest)
   - **Default output format**: `json`

**Note**: If you don't have AWS access keys, create them:
1. Go to AWS Console → IAM → Users
2. Click your username → Security Credentials tab
3. Click "Create access key"
4. Choose "Command Line Interface (CLI)"
5. Download and save the keys securely

---

## Step 2: Set Up Your Environment Variables

Open PowerShell in your project directory:

```powershell
cd C:\Users\haige\Documents\AI-projects\alpaca-trading

# Set your Alpaca credentials
$env:ALPACA_API_KEY = "your_live_api_key_here"
$env:ALPACA_SECRET_KEY = "your_live_secret_key_here"
$env:ALPACA_BASE_URL = "https://api.alpaca.markets"  # Use paper-api for testing first!

# Optional: Customize deployment
$env:STACK_NAME = "alpaca-trading-bot"
$env:AWS_REGION = "us-east-1"
```

**⚠️ IMPORTANT**: Start with **paper trading** to test:
```powershell
$env:ALPACA_BASE_URL = "https://paper-api.alpaca.markets"
```

---

## Step 3: Review Costs

### Estimated Monthly Costs

| Service | Usage | Cost |
|---------|-------|------|
| **Lambda** | 8,640 invocations/month (every 5 min) | **$0.00** (Free tier: 1M requests) |
| **Lambda Compute** | 300ms × 8,640 × 256MB | **$0.00** (Free tier: 400K GB-seconds) |
| **EventBridge** | 8,640 scheduled events | **$0.00** (Free tier: 14M custom events) |
| **S3 Storage** | ~1 KB state file | **$0.00** (Free tier: 5 GB) |
| **S3 Requests** | ~8,640 GET/PUT/month | **$0.00** (Free tier: 20K requests) |
| **Secrets Manager** | 1 secret | **$0.40** |
| **CloudWatch Logs** | ~10 MB/month | **$0.00** (Free tier: 5 GB) |
| **CloudFormation** | 1 stack | **$0.00** |

**Total Estimated Cost: ~$0.40/month** (just Secrets Manager)

**Note**: If you exceed free tiers:
- Lambda: $0.20 per 1M requests
- Lambda compute: $0.0000166667 per GB-second
- EventBridge: $1.00 per 1M events
- S3: $0.023 per GB/month

---

## Step 4: Deploy to AWS

### Option A: Automated Deployment (Recommended)

Run the PowerShell deployment script:

```powershell
.\deploy_aws.ps1
```

This will:
1. Create deployment package
2. Upload to S3
3. Deploy CloudFormation stack
4. Update Lambda functions

**Expected time**: 5-10 minutes

### Option B: Manual Deployment

If you prefer step-by-step control:

#### 4.1 Create Deployment Package

```powershell
# Create directory
New-Item -ItemType Directory -Force -Path deploy_package

# Copy code files
Copy-Item trading_bot_aws.py deploy_package\
Copy-Item friday_trade_aws.py deploy_package\

# Install dependencies
pip install -r requirements_aws.txt -t deploy_package\ --quiet

# Create ZIP
Compress-Archive -Path deploy_package\* -DestinationPath deployment.zip -Force
```

#### 4.2 Create S3 Bucket for Deployment

```powershell
$BUCKET_NAME = "alpaca-trading-bot-deployments-$(Get-Random)"
aws s3 mb s3://$BUCKET_NAME --region us-east-1
aws s3 cp deployment.zip s3://$BUCKET_NAME/
```

#### 4.3 Deploy CloudFormation Stack

```powershell
aws cloudformation deploy `
    --template-file cloudformation.yaml `
    --stack-name alpaca-trading-bot `
    --parameter-overrides `
        AlpacaApiKey="$env:ALPACA_API_KEY" `
        AlpacaSecretKey="$env:ALPACA_SECRET_KEY" `
        AlpacaBaseUrl="$env:ALPACA_BASE_URL" `
        S3StateBucket="alpaca-trading-bot-state" `
    --capabilities CAPABILITY_NAMED_IAM `
    --region us-east-1
```

**Expected time**: 3-5 minutes

#### 4.4 Update Lambda Function Code

```powershell
# Get function ARN from CloudFormation output
$FUNCTION_ARN = aws cloudformation describe-stacks `
    --stack-name alpaca-trading-bot `
    --query 'Stacks[0].Outputs[?OutputKey==`TradingBotFunctionArn`].OutputValue' `
    --output text

# Update function code
aws lambda update-function-code `
    --function-name $FUNCTION_ARN `
    --zip-file fileb://deployment.zip

# Update Friday trade function
$FRIDAY_ARN = aws cloudformation describe-stacks `
    --stack-name alpaca-trading-bot `
    --query 'Stacks[0].Outputs[?OutputKey==`FridayTradeFunctionArn`].OutputValue' `
    --output text

aws lambda update-function-code `
    --function-name $FRIDAY_ARN `
    --zip-file fileb://deployment.zip
```

---

## Step 5: Verify Deployment

### 5.1 Check CloudFormation Stack

```powershell
aws cloudformation describe-stacks --stack-name alpaca-trading-bot
```

Look for `"StackStatus": "CREATE_COMPLETE"`

### 5.2 Check Lambda Functions

```powershell
aws lambda list-functions --query 'Functions[?contains(FunctionName, `alpaca`)].FunctionName'
```

You should see:
- `alpaca-trading-bot`
- `alpaca-friday-trade`

### 5.3 Check EventBridge Rules

```powershell
aws events list-rules --query 'Rules[?contains(Name, `alpaca`)].Name'
```

You should see:
- `alpaca-trading-bot-schedule`
- `alpaca-friday-trade-schedule`

### 5.4 Test Lambda Function Manually

```powershell
aws lambda invoke `
    --function-name alpaca-trading-bot `
    --payload '{}' `
    response.json

# View response
Get-Content response.json
```

---

## Step 6: Monitor Your Bot

### 6.1 View Lambda Logs

```powershell
# Follow logs in real-time
aws logs tail /aws/lambda/alpaca-trading-bot --follow

# View recent logs
aws logs tail /aws/lambda/alpaca-trading-bot --since 1h
```

### 6.2 Check CloudWatch Metrics

1. Go to AWS Console → CloudWatch → Metrics
2. Select "Lambda" namespace
3. View:
   - Invocations (should show ~12/hour = every 5 min)
   - Errors (should be 0)
   - Duration (should be < 1 second)

### 6.3 Check S3 State File

```powershell
# Get bucket name
$BUCKET = aws cloudformation describe-stacks `
    --stack-name alpaca-trading-bot `
    --query 'Stacks[0].Outputs[?OutputKey==`StateBucketName`].OutputValue' `
    --output text

# Download state file
aws s3 cp s3://$BUCKET/trading_state.json state_backup.json

# View state
Get-Content state_backup.json
```

---

## Step 7: Cost Monitoring

### 7.1 Set Up Billing Alerts

1. Go to AWS Console → Billing → Budgets
2. Create budget:
   - Budget type: Cost budget
   - Amount: $5/month (safety buffer)
   - Alert threshold: 80% ($4)

### 7.2 View Current Costs

```powershell
# Install AWS Cost Explorer CLI (optional)
pip install awscli-plugin-cost-explorer

# Or check in AWS Console → Cost Explorer
```

---

## Troubleshooting

### Issue: "Access Denied" Errors

**Solution**: Check IAM permissions. Your user needs:
- CloudFormation: Full access
- Lambda: Full access
- IAM: Create roles (for Lambda)
- S3: Full access
- EventBridge: Full access
- Secrets Manager: Full access

### Issue: Lambda Function Not Updating

**Solution**: 
```powershell
# Wait a few seconds, then try again
Start-Sleep -Seconds 5
aws lambda update-function-code --function-name alpaca-trading-bot --zip-file fileb://deployment.zip
```

### Issue: EventBridge Rule Not Triggering

**Solution**: Check rule state:
```powershell
aws events describe-rule --name alpaca-trading-bot-schedule
```

Should show `"State": "ENABLED"`

### Issue: Lambda Timeout

**Solution**: Increase timeout in CloudFormation (currently 300 seconds = 5 minutes)

---

## Maintenance

### Update Code

After making changes to `trading_bot_aws.py`:

```powershell
# Recreate deployment package
New-Item -ItemType Directory -Force -Path deploy_package
Copy-Item trading_bot_aws.py deploy_package\
Copy-Item friday_trade_aws.py deploy_package\
pip install -r requirements_aws.txt -t deploy_package\ --quiet
Compress-Archive -Path deploy_package\* -DestinationPath deployment.zip -Force

# Update Lambda
aws lambda update-function-code --function-name alpaca-trading-bot --zip-file fileb://deployment.zip
```

### Disable/Enable Bot

```powershell
# Disable
aws events disable-rule --name alpaca-trading-bot-schedule

# Enable
aws events enable-rule --name alpaca-trading-bot-schedule
```

### Delete Everything

```powershell
# Delete CloudFormation stack (deletes everything)
aws cloudformation delete-stack --stack-name alpaca-trading-bot

# Wait for deletion (check status)
aws cloudformation describe-stacks --stack-name alpaca-trading-bot
```

---

## Security Best Practices

1. **Never commit credentials** - They're stored in Secrets Manager
2. **Use IAM roles** - Lambda uses IAM role, not your user credentials
3. **Enable CloudTrail** - Audit all API calls
4. **Rotate secrets** - Update Alpaca API keys periodically
5. **Monitor costs** - Set up billing alerts

---

## Next Steps

1. ✅ Deploy to AWS (follow steps above)
2. ✅ Test with paper trading first
3. ✅ Monitor for a few days
4. ✅ Switch to live trading when ready
5. ✅ Set up billing alerts

---

## Quick Reference Commands

```powershell
# Deploy everything
.\deploy_aws.ps1

# View logs
aws logs tail /aws/lambda/alpaca-trading-bot --follow

# Test function
aws lambda invoke --function-name alpaca-trading-bot --payload '{}' response.json

# Disable bot
aws events disable-rule --name alpaca-trading-bot-schedule

# Enable bot
aws events enable-rule --name alpaca-trading-bot-schedule

# Check costs
aws ce get-cost-and-usage --time-period Start=2025-12-01,End=2025-12-31 --granularity MONTHLY --metrics BlendedCost
```

---

## Support

- AWS Documentation: https://docs.aws.amazon.com/
- Lambda Documentation: https://docs.aws.amazon.com/lambda/
- CloudFormation Documentation: https://docs.aws.amazon.com/cloudformation/

