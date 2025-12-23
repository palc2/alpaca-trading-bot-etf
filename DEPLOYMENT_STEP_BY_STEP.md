# Step-by-Step Deployment Guide

## Prerequisites Check

### Step 1: Verify AWS CLI is installed and configured
```powershell
aws --version
aws sts get-caller-identity
```

You should see:
- AWS CLI version
- Your AWS account ID and user name (pc2_26)

### Step 2: Set Environment Variables
```powershell
# Set your Alpaca API credentials
$env:ALPACA_API_KEY='your-api-key-here'
$env:ALPACA_SECRET_KEY='your-secret-key-here'

# Optional: Set custom values (or use defaults)
$env:STACK_NAME='alpaca-trading-bot'
$env:AWS_REGION='us-east-1'
$env:ALPACA_BASE_URL='https://paper-api.alpaca.markets'
$env:S3_STATE_BUCKET='alpaca-trading-bot-state'
```

**Important:** Replace `your-api-key-here` and `your-secret-key-here` with your actual Alpaca credentials.

### Step 3: Clean Up Any Existing Failed Stacks

Check for existing stacks:
```powershell
aws cloudformation list-stacks --region us-east-1 --stack-status-filter DELETE_FAILED CREATE_FAILED ROLLBACK_COMPLETE REVIEW_IN_PROGRESS --query 'StackSummaries[?contains(StackName, `alpaca`)].{Name:StackName,Status:StackStatus}' --output table
```

If you see any stacks, delete them:
```powershell
# For each stack found, delete it:
aws cloudformation delete-stack --stack-name <stack-name> --region us-east-1

# Wait for deletion to complete (check status):
aws cloudformation describe-stacks --stack-name <stack-name> --region us-east-1
```

### Step 4: Clean Up Any Remaining Resources

Check for Lambda functions:
```powershell
aws lambda list-functions --region us-east-1 --query 'Functions[?contains(FunctionName, `alpaca`)].FunctionName' --output table
```

If any exist, delete them:
```powershell
aws lambda delete-function --function-name <function-name> --region us-east-1
```

Check for Secrets Manager secrets:
```powershell
aws secretsmanager list-secrets --region us-east-1 --query 'SecretList[?contains(Name, `alpaca`)].Name' --output table
```

If any exist, delete them:
```powershell
aws secretsmanager delete-secret --secret-id <secret-name> --region us-east-1 --force-delete-without-recovery
```

Check for EventBridge rules:
```powershell
aws events list-rules --region us-east-1 --query 'Rules[?contains(Name, `alpaca`)].Name' --output table
```

If any exist, delete them:
```powershell
aws events delete-rule --name <rule-name> --region us-east-1
```

### Step 5: Verify Clean State

Run this to check everything is clean:
```powershell
Write-Host "Checking CloudFormation stacks..." -ForegroundColor Yellow
aws cloudformation list-stacks --region us-east-1 --query 'StackSummaries[?contains(StackName, `alpaca`)].{Name:StackName,Status:StackStatus}' --output table

Write-Host "`nChecking Lambda functions..." -ForegroundColor Yellow
aws lambda list-functions --region us-east-1 --query 'Functions[?contains(FunctionName, `alpaca`)].FunctionName' --output table

Write-Host "`nChecking Secrets..." -ForegroundColor Yellow
aws secretsmanager list-secrets --region us-east-1 --query 'SecretList[?contains(Name, `alpaca`)].Name' --output table

Write-Host "`nChecking EventBridge rules..." -ForegroundColor Yellow
aws events list-rules --region us-east-1 --query 'Rules[?contains(Name, `alpaca`)].Name' --output table
```

All should return empty or no results.

## Deployment Steps

### Step 6: Run the Deployment Script

```powershell
.\deploy_aws.ps1
```

The script will:
1. ✅ Check AWS CLI is installed
2. ✅ Verify environment variables are set
3. ✅ Create deployment package
4. ✅ Install dependencies
5. ✅ Upload to S3
6. ✅ Deploy CloudFormation stack
7. ✅ Update Lambda function code

### Step 7: Monitor Deployment

Watch the output. The deployment typically takes 2-5 minutes.

If you see errors, check:
```powershell
.\check_stack_events.ps1 -StackName alpaca-trading-bot -Region us-east-1
```

### Step 8: Verify Successful Deployment

After deployment completes, verify:

```powershell
# Check stack status
aws cloudformation describe-stacks --stack-name alpaca-trading-bot --region us-east-1 --query 'Stacks[0].StackStatus' --output text

# Should show: CREATE_COMPLETE

# Get stack outputs
aws cloudformation describe-stacks --stack-name alpaca-trading-bot --region us-east-1 --query 'Stacks[0].Outputs' --output table

# Check Lambda function exists
aws lambda get-function --function-name alpaca-trading-bot-function --region us-east-1 --query 'Configuration.FunctionName' --output text

# Check EventBridge rule
aws events describe-rule --name alpaca-trading-bot-schedule --region us-east-1 --query 'Name' --output text
```

### Step 9: Test the Lambda Function

```powershell
# Invoke the function manually
aws lambda invoke --function-name alpaca-trading-bot-function --region us-east-1 --payload '{}' response.json

# View the response
Get-Content response.json

# Check CloudWatch logs
aws logs tail /aws/lambda/alpaca-trading-bot-function --follow --region us-east-1
```

## Troubleshooting

### If deployment fails:

1. **Check the error message** - The script will show detailed errors
2. **Run the validation checker:**
   ```powershell
   .\check_validation_error.ps1 -StackName alpaca-trading-bot
   ```
3. **Check IAM permissions** - Ensure you have all required permissions (see AWS_PERMISSIONS_REQUIRED.md)
4. **Check stack events:**
   ```powershell
   .\check_stack_events.ps1 -StackName alpaca-trading-bot
   ```

### Common Issues:

- **"Resource already exists"** - A resource with that name exists. Delete it or use a different stack name.
- **"Insufficient permissions"** - Add the required IAM permissions (see AWS_PERMISSIONS_REQUIRED.md)
- **"Validation failed"** - Check the validation error script output

## Next Steps After Successful Deployment

1. The Lambda function will run automatically every 5 minutes via EventBridge
2. Monitor logs in CloudWatch: `/aws/lambda/alpaca-trading-bot-function`
3. Check S3 bucket for trading state: `alpaca-trading-bot-alpaca-trading-bot-state-{AccountId}`
4. View in AWS Console:
   - Lambda: https://console.aws.amazon.com/lambda/home?region=us-east-1
   - CloudFormation: https://console.aws.amazon.com/cloudformation/home?region=us-east-1

