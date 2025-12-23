# Quick deployment script with pre-flight checks

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Alpaca Trading Bot - Quick Deploy" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check AWS CLI
Write-Host "Step 1: Checking AWS CLI..." -ForegroundColor Yellow
$awsVersion = aws --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  [OK] AWS CLI found: $awsVersion" -ForegroundColor Green
} else {
    Write-Host "  [FAILED] AWS CLI not found. Please install it first." -ForegroundColor Red
    exit 1
}

# Step 2: Check AWS credentials
Write-Host "`nStep 2: Checking AWS credentials..." -ForegroundColor Yellow
$identityOutput = aws sts get-caller-identity --output json 2>&1
if ($LASTEXITCODE -eq 0) {
    $identity = $identityOutput | ConvertFrom-Json
    Write-Host "  [OK] Authenticated as: $($identity.Arn)" -ForegroundColor Green
    Write-Host "  [OK] Account ID: $($identity.AccountId)" -ForegroundColor Green
} else {
    Write-Host "  [FAILED] AWS credentials not configured. Run 'aws configure'" -ForegroundColor Red
    exit 1
}

# Step 3: Check environment variables
Write-Host "`nStep 3: Checking environment variables..." -ForegroundColor Yellow
$missing = $false
if (-not $env:ALPACA_API_KEY) {
    Write-Host "  [FAILED] ALPACA_API_KEY not set" -ForegroundColor Red
    Write-Host "    Set it with: `$env:ALPACA_API_KEY='your-key'" -ForegroundColor Yellow
    $missing = $true
} else {
    Write-Host "  [OK] ALPACA_API_KEY is set" -ForegroundColor Green
}

if (-not $env:ALPACA_SECRET_KEY) {
    Write-Host "  [FAILED] ALPACA_SECRET_KEY not set" -ForegroundColor Red
    Write-Host "    Set it with: `$env:ALPACA_SECRET_KEY='your-secret'" -ForegroundColor Yellow
    $missing = $true
} else {
    Write-Host "  [OK] ALPACA_SECRET_KEY is set" -ForegroundColor Green
}

if ($missing) {
    Write-Host ""
    Write-Host "Please set the missing environment variables and run this script again." -ForegroundColor Red
    exit 1
}

# Step 4: Set defaults if not set
if (-not $env:STACK_NAME) { $env:STACK_NAME = "alpaca-trading-bot" }
if (-not $env:AWS_REGION) { $env:AWS_REGION = "us-east-1" }
if (-not $env:ALPACA_BASE_URL) { $env:ALPACA_BASE_URL = "https://paper-api.alpaca.markets" }
if (-not $env:S3_STATE_BUCKET) { $env:S3_STATE_BUCKET = "alpaca-trading-bot-state" }

Write-Host "`nConfiguration:" -ForegroundColor Cyan
Write-Host "  Stack Name: $env:STACK_NAME"
Write-Host "  Region: $env:AWS_REGION"
Write-Host "  Alpaca Base URL: $env:ALPACA_BASE_URL"
Write-Host "  S3 State Bucket: $env:S3_STATE_BUCKET"
Write-Host ""

# Step 5: Check for existing stacks
Write-Host "Step 4: Checking for existing stacks..." -ForegroundColor Yellow
$existingStacks = aws cloudformation list-stacks `
    --region $env:AWS_REGION `
    --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE CREATE_IN_PROGRESS UPDATE_IN_PROGRESS REVIEW_IN_PROGRESS `
    --query "StackSummaries[?StackName=='$env:STACK_NAME'].StackStatus" `
    --output text 2>&1

if ($existingStacks -and $existingStacks -ne "None") {
    Write-Host "  [WARNING] Stack '$env:STACK_NAME' exists with status: $existingStacks" -ForegroundColor Yellow
    Write-Host "    The deployment script will attempt to update it." -ForegroundColor Gray
} else {
    Write-Host "  [OK] No existing stack found. Will create new stack." -ForegroundColor Green
}

# Step 6: Ask for confirmation
Write-Host ""
$confirm = Read-Host "Ready to deploy? (yes/no)"
if ($confirm -ne "yes" -and $confirm -ne "y") {
    Write-Host "Deployment cancelled." -ForegroundColor Yellow
    exit 0
}

# Step 7: Run deployment
Write-Host ""
Write-Host "Starting deployment..." -ForegroundColor Cyan
Write-Host ""

& .\deploy_aws.ps1

