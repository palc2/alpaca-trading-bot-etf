# Quick AWS Deployment Checklist

Follow these steps in order. Check each box as you complete it.

## Pre-Deployment Setup

- [ ] **Step 1**: Install AWS CLI
  - Download: https://aws.amazon.com/cli/
  - Install the Windows MSI
  - Verify: `aws --version`

- [ ] **Step 2**: Configure AWS Credentials
  ```powershell
  aws configure
  ```
  - Get Access Key from: AWS Console → IAM → Users → Your User → Security Credentials
  - Region: `us-east-1` (cheapest)
  - Output: `json`

- [ ] **Step 3**: Set Alpaca Credentials
  ```powershell
  cd C:\Users\haige\Documents\AI-projects\alpaca-trading
  $env:ALPACA_API_KEY = "your_api_key"
  $env:ALPACA_SECRET_KEY = "your_secret_key"
  $env:ALPACA_BASE_URL = "https://paper-api.alpaca.markets"  # Test with paper first!
  ```

## Deployment

- [ ] **Step 4**: Run Deployment Script
  ```powershell
  .\deploy_aws.ps1
  ```
  
  **Expected output:**
  - ✅ Creating deployment package
  - ✅ Installing dependencies
  - ✅ Deploying CloudFormation stack (takes 3-5 minutes)
  - ✅ Updating Lambda functions
  - ✅ Deployment complete!

- [ ] **Step 5**: Verify Deployment
  ```powershell
  # Check stack status
  aws cloudformation describe-stacks --stack-name alpaca-trading-bot
  
  # Should show: "StackStatus": "CREATE_COMPLETE"
  ```

## Testing

- [ ] **Step 6**: Test Lambda Function
  ```powershell
  aws lambda invoke --function-name alpaca-trading-bot --payload '{}' response.json
  Get-Content response.json
  ```

- [ ] **Step 7**: View Logs
  ```powershell
  aws logs tail /aws/lambda/alpaca-trading-bot --follow
  ```

## Cost Monitoring

- [ ] **Step 8**: Set Up Billing Alert
  1. Go to: AWS Console → Billing → Budgets
  2. Create budget: $5/month
  3. Alert at: 80% ($4)

## Going Live

- [ ] **Step 9**: Switch to Live Trading (when ready)
  ```powershell
  # Update secret in Secrets Manager
  # Or redeploy with live credentials:
  $env:ALPACA_BASE_URL = "https://api.alpaca.markets"
  .\deploy_aws.ps1
  ```

---

## Estimated Costs

**Monthly**: ~$0.40 (just Secrets Manager)
- Lambda: FREE (within free tier)
- EventBridge: FREE (within free tier)
- S3: FREE (within free tier)
- Secrets Manager: $0.40/month

**Yearly**: ~$5

---

## Troubleshooting

**"Access Denied"**: Check IAM permissions
**"Stack creation failed"**: Check CloudFormation events in AWS Console
**"Lambda timeout"**: Function is taking too long (unlikely)

---

## Need Help?

See `AWS_SETUP_GUIDE.md` for detailed instructions.

