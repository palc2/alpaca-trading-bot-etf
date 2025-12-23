#!/bin/bash
# AWS Deployment Script for Alpaca Trading Bot

set -e

echo "=========================================="
echo "Alpaca Trading Bot - AWS Deployment"
echo "=========================================="
echo ""

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if required environment variables are set
if [ -z "$ALPACA_API_KEY" ] || [ -z "$ALPACA_SECRET_KEY" ]; then
    echo "❌ Please set ALPACA_API_KEY and ALPACA_SECRET_KEY environment variables"
    exit 1
fi

# Set default values
STACK_NAME="${STACK_NAME:-alpaca-trading-bot}"
REGION="${AWS_REGION:-us-east-1}"
ALPACA_BASE_URL="${ALPACA_BASE_URL:-https://api.alpaca.markets}"
S3_BUCKET="${S3_STATE_BUCKET:-alpaca-trading-bot-state}"

echo "Configuration:"
echo "  Stack Name: $STACK_NAME"
echo "  Region: $REGION"
echo "  Alpaca Base URL: $ALPACA_BASE_URL"
echo "  S3 State Bucket: $S3_BUCKET"
echo ""

# Create deployment package
echo "📦 Creating deployment package..."
mkdir -p deploy_package
cp trading_bot_aws.py deploy_package/
cp friday_trade_aws.py deploy_package/

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements_aws.txt -t deploy_package/ --quiet

# Create ZIP file
echo "📦 Creating ZIP file..."
cd deploy_package
zip -r ../deployment.zip . -q
cd ..

# Upload to S3 (for CloudFormation)
DEPLOYMENT_BUCKET="${DEPLOYMENT_BUCKET:-alpaca-trading-bot-deployments}"
echo "☁️  Uploading deployment package to S3..."
aws s3 mb s3://$DEPLOYMENT_BUCKET --region $REGION 2>/dev/null || true
aws s3 cp deployment.zip s3://$DEPLOYMENT_BUCKET/ --region $REGION

# Deploy CloudFormation stack
echo "🚀 Deploying CloudFormation stack..."
aws cloudformation deploy \
    --template-file cloudformation.yaml \
    --stack-name $STACK_NAME \
    --parameter-overrides \
        AlpacaApiKey="$ALPACA_API_KEY" \
        AlpacaSecretKey="$ALPACA_SECRET_KEY" \
        AlpacaBaseUrl="$ALPACA_BASE_URL" \
        S3StateBucket="$S3_BUCKET" \
    --capabilities CAPABILITY_NAMED_IAM \
    --region $REGION

# Update Lambda function code
echo "🔄 Updating Lambda function code..."
LAMBDA_FUNCTION=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --query 'Stacks[0].Outputs[?OutputKey==`TradingBotFunctionArn`].OutputValue' \
    --output text \
    --region $REGION)

aws lambda update-function-code \
    --function-name $LAMBDA_FUNCTION \
    --zip-file fileb://deployment.zip \
    --region $REGION

FRIDAY_FUNCTION=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --query 'Stacks[0].Outputs[?OutputKey==`FridayTradeFunctionArn`].OutputValue' \
    --output text \
    --region $REGION)

aws lambda update-function-code \
    --function-name $FRIDAY_FUNCTION \
    --zip-file fileb://deployment.zip \
    --region $REGION

echo ""
echo "✅ Deployment complete!"
echo ""
echo "Next steps:"
echo "  1. Check CloudFormation stack: aws cloudformation describe-stacks --stack-name $STACK_NAME"
echo "  2. View Lambda logs: aws logs tail /aws/lambda/alpaca-trading-bot --follow"
echo "  3. Test Friday trade: aws lambda invoke --function-name alpaca-friday-trade output.json"

# Cleanup
rm -rf deploy_package deployment.zip

