# Email Notifications Setup Guide

## Overview

Your trading bot can now send email notifications whenever a trade is executed. This uses AWS SES (Simple Email Service).

## Step 1: Verify Your Email Address in SES

Before emails can be sent, you need to verify your email address in AWS SES:

### Via AWS Console:

1. Go to: https://console.aws.amazon.com/ses/home?region=us-east-1
2. Click "Verified identities" in the left menu
3. Click "Create identity"
4. Choose "Email address"
5. Enter your email address
6. Click "Create identity"
7. Check your email inbox for a verification email from AWS
8. Click the verification link in the email

### Via AWS CLI:

```powershell
aws ses verify-email-identity --email-address your-email@example.com --region us-east-1
```

Then check your email and click the verification link.

## Step 2: Set Your Email Address

Set the notification email environment variable:

```powershell
$env:NOTIFICATION_EMAIL='your-email@example.com'
```

## Step 3: Deploy with Email Notifications

Deploy the updated stack:

```powershell
.\deploy_aws.ps1
```

Or if you want to set it during deployment:

```powershell
$env:NOTIFICATION_EMAIL='your-email@example.com'
.\deploy_aws.ps1
```

## Step 4: Update Lambda Function Code

After deploying, rebuild and update the Lambda function:

```powershell
.\build_lambda_package_docker.ps1
.\update_lambda_code.ps1
```

## What You'll Receive

When a trade is executed, you'll receive an email with:
- Purchase number (1st, 2nd, or 3rd)
- Cash amount used
- Number of shares purchased for each symbol
- Total purchases this month
- Timestamp

## Troubleshooting

### "Email address not verified" Error

If you see this in the logs, your email address isn't verified in SES:
1. Go to AWS SES Console
2. Verify your email address (see Step 1)
3. Wait a few minutes for verification to complete
4. The next trade will send an email

### "MessageRejected" Error

This means your email isn't verified. Follow Step 1 above.

### No Emails Received

1. Check Lambda logs: `aws logs tail /aws/lambda/alpaca-trading-bot-function --follow`
2. Verify email is set: Check CloudFormation stack outputs
3. Check spam folder
4. Verify email in SES Console

## Cost

- AWS SES: **Free** for first 62,000 emails/month (if sending from EC2/Lambda)
- No additional cost for email notifications

## Testing

To test email notifications, you can manually invoke the Lambda function:

```powershell
aws lambda invoke --function-name alpaca-trading-bot-function --payload "{}" response.json --region us-east-1
```

If a trade is executed, you should receive an email within seconds.

