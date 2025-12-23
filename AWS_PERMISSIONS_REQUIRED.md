# AWS IAM Permissions Required for Deployment

Your IAM user (`pc2_26`) needs the following permissions to deploy the Alpaca Trading Bot.

## Quick Fix: Use PowerUserAccess (Recommended for Testing)

The easiest way is to attach the **PowerUserAccess** managed policy to your IAM user. This grants most permissions needed (except IAM role creation).

**Steps:**
1. Go to AWS Console → IAM → Users → `pc2_26`
2. Click "Add permissions" → "Attach policies directly"
3. Search for and select `PowerUserAccess`
4. Click "Add permissions"

**Note:** PowerUserAccess doesn't include IAM role creation. You'll also need to add:
- `iam:CreateRole`
- `iam:AttachRolePolicy`
- `iam:PassRole`

## Detailed Permissions (Minimum Required)

If you need fine-grained permissions, here's what's required:

### CloudFormation
```json
{
  "Effect": "Allow",
  "Action": [
    "cloudformation:CreateStack",
    "cloudformation:UpdateStack",
    "cloudformation:DescribeStacks",
    "cloudformation:DescribeStackEvents",
    "cloudformation:DescribeStackResources"
  ],
  "Resource": "*"
}
```

### Lambda
```json
{
  "Effect": "Allow",
  "Action": [
    "lambda:CreateFunction",
    "lambda:UpdateFunctionCode",
    "lambda:GetFunction",
    "lambda:UpdateFunctionConfiguration",
    "lambda:AddPermission"
  ],
  "Resource": "*"
}
```

### IAM (for Lambda execution role)
```json
{
  "Effect": "Allow",
  "Action": [
    "iam:CreateRole",
    "iam:AttachRolePolicy",
    "iam:PassRole",
    "iam:GetRole"
  ],
  "Resource": "arn:aws:iam::*:role/alpaca-trading-bot-*"
}
```

### S3
```json
{
  "Effect": "Allow",
  "Action": [
    "s3:CreateBucket",
    "s3:PutObject",
    "s3:GetObject",
    "s3:ListBucket"
  ],
  "Resource": [
    "arn:aws:s3:::alpaca-trading-bot-*",
    "arn:aws:s3:::alpaca-trading-bot-deployments*"
  ]
}
```

### Secrets Manager
```json
{
  "Effect": "Allow",
  "Action": [
    "secretsmanager:CreateSecret",
    "secretsmanager:GetSecretValue",
    "secretsmanager:DescribeSecret",
    "secretsmanager:UpdateSecret"
  ],
  "Resource": "arn:aws:secretsmanager:*:*:secret:alpaca-trading-bot-*"
}
```

### EventBridge (CloudWatch Events)
```json
{
  "Effect": "Allow",
  "Action": [
    "events:PutRule",
    "events:PutTargets",
    "events:DescribeRule"
  ],
  "Resource": "arn:aws:events:*:*:rule/alpaca-*"
}
```

## Complete Policy (Copy-Paste Ready)

Here's a complete policy you can attach to your IAM user:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "cloudformation:*",
        "lambda:*",
        "s3:*",
        "secretsmanager:*",
        "events:*",
        "iam:CreateRole",
        "iam:AttachRolePolicy",
        "iam:PassRole",
        "iam:GetRole",
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "*"
    }
  ]
}
```

## How to Add Permissions

1. **Via AWS Console:**
   - Go to: AWS Console → IAM → Users → `pc2_26`
   - Click "Add permissions" → "Create inline policy"
   - Choose JSON tab
   - Paste the policy above
   - Name it: `AlpacaTradingBotDeployment`
   - Click "Create policy"

2. **Via AWS CLI:**
   ```powershell
   # Save the policy JSON to a file: policy.json
   aws iam put-user-policy `
     --user-name pc2_26 `
     --policy-name AlpacaTradingBotDeployment `
     --policy-document file://policy.json
   ```

## Verify Permissions

After adding permissions, test with:

```powershell
aws cloudformation describe-stacks --stack-name alpaca-trading-bot --region us-east-1
```

If you get `AccessDenied`, the permissions haven't propagated yet (wait 1-2 minutes) or you need additional permissions.

## Troubleshooting

**Error: "is not authorized to perform: cloudformation:DescribeStacks"**
- Solution: Add CloudFormation permissions (see above)

**Error: "Cannot create bucket"**
- Solution: Add S3 CreateBucket permission, or use a globally unique bucket name

**Error: "is not authorized to perform: iam:PassRole"**
- Solution: Add IAM PassRole permission for the Lambda execution role

**Error: "is not authorized to perform: lambda:CreateFunction"**
- Solution: Add Lambda CreateFunction permission

## Security Note

The permissions above are for **deployment only**. Once deployed, the Lambda function uses its own IAM role (created by CloudFormation) with minimal permissions (S3 read/write, Secrets Manager read).

