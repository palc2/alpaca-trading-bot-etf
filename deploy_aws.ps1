# AWS Deployment Script for Alpaca Trading Bot (PowerShell)

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Alpaca Trading Bot - AWS Deployment" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if AWS CLI is installed
$awsCliFound = $false
try {
    $null = Get-Command aws -ErrorAction Stop
    $awsCliFound = $true
} catch {
    # Check common installation locations
    $awsCliPaths = @(
        "C:\Program Files\Amazon\AWSCLIV2\aws.exe",
        "C:\Program Files (x86)\Amazon\AWSCLIV2\aws.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python*\Scripts\aws.exe"
    )
    
    foreach ($path in $awsCliPaths) {
        if (Test-Path $path) {
            $awsDir = Split-Path $path -Parent
            if ($env:PATH -notlike "*$awsDir*") {
                $env:PATH = "$awsDir;$env:PATH"
                Write-Host "Found AWS CLI at: $path" -ForegroundColor Yellow
                Write-Host "Added to PATH for this session" -ForegroundColor Yellow
            }
            $awsCliFound = $true
            break
        }
    }
    
    # If we found AWS CLI but it's still not working, try one more time after adding to PATH
    if ($awsCliFound) {
        try {
            $null = Get-Command aws -ErrorAction Stop
        } catch {
            # Still not working, might need to check again
            $awsCliFound = $false
        }
    }
    
    if (-not $awsCliFound) {
        Write-Host "ERROR: AWS CLI is not installed or not found in PATH." -ForegroundColor Red
        Write-Host "" -ForegroundColor Red
        Write-Host "Please install AWS CLI:" -ForegroundColor Yellow
        Write-Host "  1. Download: https://awscli.amazonaws.com/AWSCLIV2.msi" -ForegroundColor Yellow
        Write-Host "  2. Run the installer" -ForegroundColor Yellow
        Write-Host "  3. Restart PowerShell and try again" -ForegroundColor Yellow
        Write-Host "" -ForegroundColor Yellow
        Write-Host "Or add AWS CLI to your PATH manually." -ForegroundColor Yellow
        exit 1
    }
}

# Verify AWS CLI is accessible
try {
    $awsVersion = aws --version 2>&1
    Write-Host "AWS CLI found: $awsVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: AWS CLI found but not working. Please check installation." -ForegroundColor Red
    exit 1
}

# Check if required environment variables are set
if (-not $env:ALPACA_API_KEY -or -not $env:ALPACA_SECRET_KEY) {
    Write-Host "ERROR: Please set ALPACA_API_KEY and ALPACA_SECRET_KEY environment variables" -ForegroundColor Red
    Write-Host "   Example: `$env:ALPACA_API_KEY='your_key'" -ForegroundColor Yellow
    exit 1
}

# Set default values
$STACK_NAME = if ($env:STACK_NAME) { $env:STACK_NAME } else { "alpaca-trading-bot" }
$REGION = if ($env:AWS_REGION) { $env:AWS_REGION } else { "us-east-1" }
$ALPACA_BASE_URL = if ($env:ALPACA_BASE_URL) { $env:ALPACA_BASE_URL } else { "https://api.alpaca.markets" }
$S3_BUCKET = if ($env:S3_STATE_BUCKET) { $env:S3_STATE_BUCKET } else { "alpaca-trading-bot-state" }

Write-Host "Configuration:" -ForegroundColor Green
Write-Host "  Stack Name: $STACK_NAME"
Write-Host "  Region: $REGION"
Write-Host "  Alpaca Base URL: $ALPACA_BASE_URL"
Write-Host "  S3 State Bucket: $S3_BUCKET"
Write-Host ""

# Create deployment package
Write-Host "Creating deployment package..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path deploy_package | Out-Null
Copy-Item trading_bot_aws.py deploy_package\
# Note: Friday trade excluded per user request

# Install dependencies for Linux (Lambda runtime)
Write-Host "Installing dependencies for Linux (Lambda runtime)..." -ForegroundColor Yellow
Write-Host "  Note: This may take a few minutes as we're installing Linux-compatible packages..." -ForegroundColor Gray

# Use pip with --platform flag to target Linux
# This ensures packages are compatible with Lambda's Linux environment
pip install -r requirements_aws.txt -t deploy_package\ --platform manylinux2014_x86_64 --only-binary=:all: --implementation cp --python-version 3.11 --no-deps 2>&1 | Out-Null

# If platform-specific install fails, try regular install (will work for pure Python packages)
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Platform-specific install had issues, trying standard install..." -ForegroundColor Yellow
    pip install -r requirements_aws.txt -t deploy_package\ --quiet
}

# Install dependencies without platform restrictions (for packages that don't have binary wheels)
pip install -r requirements_aws.txt -t deploy_package\ --quiet --upgrade

# Create ZIP file
Write-Host "Creating ZIP file..." -ForegroundColor Yellow
Compress-Archive -Path deploy_package\* -DestinationPath deployment.zip -Force

# Upload to S3 (for CloudFormation)
$DEPLOYMENT_BUCKET = if ($env:DEPLOYMENT_BUCKET) { $env:DEPLOYMENT_BUCKET } else { "alpaca-trading-bot-deployments" }
Write-Host "Uploading deployment package to S3..." -ForegroundColor Yellow

# Check if bucket exists, create if it doesn't
$bucketExists = aws s3 ls "s3://$DEPLOYMENT_BUCKET" --region $REGION 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Creating S3 bucket: $DEPLOYMENT_BUCKET" -ForegroundColor Yellow
    $createResult = aws s3 mb s3://$DEPLOYMENT_BUCKET --region $REGION 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to create S3 bucket: $createResult" -ForegroundColor Red
        Write-Host "You may need S3 permissions or the bucket name may already exist globally." -ForegroundColor Yellow
        Write-Host "Try setting DEPLOYMENT_BUCKET to a unique name: `$env:DEPLOYMENT_BUCKET='your-unique-bucket-name'" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "Bucket created successfully" -ForegroundColor Green
} else {
    Write-Host "Bucket already exists: $DEPLOYMENT_BUCKET" -ForegroundColor Green
}

# Upload deployment package
$uploadResult = aws s3 cp deployment.zip s3://$DEPLOYMENT_BUCKET/ --region $REGION 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to upload to S3: $uploadResult" -ForegroundColor Red
    Write-Host "You may need S3 PutObject permissions." -ForegroundColor Yellow
    exit 1
}
Write-Host "Deployment package uploaded successfully" -ForegroundColor Green

# Check CloudFormation permissions first (only fail on AccessDenied, not if stack doesn't exist)
Write-Host "Checking AWS permissions..." -ForegroundColor Yellow
$cfCheck = aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION 2>&1
$cfError = $cfCheck | Out-String
if ($LASTEXITCODE -ne 0 -and ($cfError -match "AccessDenied" -or $cfError -match "is not authorized")) {
    Write-Host "" -ForegroundColor Red
    Write-Host "ERROR: Insufficient CloudFormation permissions!" -ForegroundColor Red
    Write-Host "" -ForegroundColor Yellow
    Write-Host "Your IAM user needs the following permissions:" -ForegroundColor Yellow
    Write-Host "  - cloudformation:* (or at least CreateStack, UpdateStack, DescribeStacks)" -ForegroundColor Yellow
    Write-Host "  - lambda:* (or at least CreateFunction, UpdateFunctionCode, GetFunction)" -ForegroundColor Yellow
    Write-Host "  - iam:CreateRole, iam:AttachRolePolicy, iam:PassRole" -ForegroundColor Yellow
    Write-Host "  - s3:* (or at least GetObject, PutObject, CreateBucket)" -ForegroundColor Yellow
    Write-Host "  - secretsmanager:* (or at least CreateSecret, GetSecretValue)" -ForegroundColor Yellow
    Write-Host "  - events:* (or at least PutRule, PutTargets)" -ForegroundColor Yellow
    Write-Host "" -ForegroundColor Yellow
    Write-Host "Contact your AWS administrator to grant these permissions." -ForegroundColor Yellow
    Write-Host "Or attach the 'PowerUserAccess' policy to your IAM user as a starting point." -ForegroundColor Yellow
    exit 1
} elseif ($LASTEXITCODE -eq 0) {
    # Stack exists, check its status
    $stackStatus = aws cloudformation describe-stacks `
        --stack-name $STACK_NAME `
        --region $REGION `
        --query 'Stacks[0].StackStatus' `
        --output text 2>&1
    
    if ($stackStatus -match "REVIEW_IN_PROGRESS" -or $stackStatus -match "CREATE_IN_PROGRESS") {
        Write-Host "" -ForegroundColor Yellow
        Write-Host "WARNING: Stack is currently being created/updated: $stackStatus" -ForegroundColor Yellow
        Write-Host "Waiting for operation to complete or fail..." -ForegroundColor Yellow
        
        # Wait a bit and check again
        Start-Sleep -Seconds 10
        $stackStatus = aws cloudformation describe-stacks `
            --stack-name $STACK_NAME `
            --region $REGION `
            --query 'Stacks[0].StackStatus' `
            --output text 2>&1
        
        if ($stackStatus -match "FAILED" -or $stackStatus -match "ROLLBACK") {
            Write-Host "Stack operation failed. Status: $stackStatus" -ForegroundColor Red
            Write-Host "You may need to delete the stack and try again." -ForegroundColor Yellow
            Write-Host "  aws cloudformation delete-stack --stack-name $STACK_NAME --region $REGION" -ForegroundColor Cyan
            exit 1
        } elseif ($stackStatus -match "COMPLETE") {
            Write-Host "Stack operation completed. Status: $stackStatus" -ForegroundColor Green
            Write-Host "Proceeding with deployment..." -ForegroundColor Green
        } else {
            Write-Host "Stack is still in progress. Please wait and try again later." -ForegroundColor Yellow
            Write-Host "Current status: $stackStatus" -ForegroundColor Yellow
            exit 1
        }
    } elseif ($stackStatus -match "DELETE_FAILED") {
        Write-Host "" -ForegroundColor Red
        Write-Host "ERROR: Stack is in DELETE_FAILED state: $stackStatus" -ForegroundColor Red
        Write-Host "The stack deletion failed due to insufficient IAM permissions." -ForegroundColor Yellow
        Write-Host "" -ForegroundColor Yellow
        Write-Host "You have two options:" -ForegroundColor Yellow
        Write-Host "" -ForegroundColor Yellow
        Write-Host "Option 1: Clean up manually (recommended)" -ForegroundColor Cyan
        Write-Host "  Run: .\cleanup_failed_stack.ps1 -StackName $STACK_NAME -Region $REGION" -ForegroundColor White
        Write-Host "  This will show you exactly what needs to be cleaned up." -ForegroundColor Gray
        Write-Host "" -ForegroundColor Yellow
        Write-Host "Option 2: Use a different stack name" -ForegroundColor Cyan
        Write-Host "  Set a new stack name and deploy:" -ForegroundColor Gray
        Write-Host "  `$env:STACK_NAME='alpaca-trading-bot-v3'" -ForegroundColor White
        Write-Host "  .\deploy_aws.ps1" -ForegroundColor White
        Write-Host "" -ForegroundColor Yellow
        exit 1
    } elseif ($stackStatus -match "FAILED" -or $stackStatus -match "ROLLBACK_COMPLETE") {
        Write-Host "" -ForegroundColor Red
        Write-Host "WARNING: Stack exists but is in FAILED state: $stackStatus" -ForegroundColor Red
        Write-Host "You must delete the failed stack before deploying again." -ForegroundColor Yellow
        Write-Host "" -ForegroundColor Yellow
        Write-Host "To delete the failed stack, run:" -ForegroundColor Yellow
        Write-Host "  aws cloudformation delete-stack --stack-name $STACK_NAME --region $REGION" -ForegroundColor Cyan
        Write-Host "" -ForegroundColor Yellow
        Write-Host "Then wait for deletion to complete and run this script again." -ForegroundColor Yellow
        Write-Host "To check deletion status: aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION" -ForegroundColor Cyan
        exit 1
    } else {
        Write-Host "Stack already exists (Status: $stackStatus), will update it" -ForegroundColor Green
    }
} else {
    Write-Host "Stack does not exist yet, will create it" -ForegroundColor Green
}

# Deploy CloudFormation stack
Write-Host "Deploying CloudFormation stack..." -ForegroundColor Yellow
# Get notification email if set
$NOTIFICATION_EMAIL = if ($env:NOTIFICATION_EMAIL) { $env:NOTIFICATION_EMAIL } else { "" }

$deployResult = aws cloudformation deploy `
    --template-file cloudformation.yaml `
    --stack-name $STACK_NAME `
    --parameter-overrides `
        AlpacaApiKey="$env:ALPACA_API_KEY" `
        AlpacaSecretKey="$env:ALPACA_SECRET_KEY" `
        AlpacaBaseUrl="$ALPACA_BASE_URL" `
        S3StateBucket="$S3_BUCKET" `
        NotificationEmail="$NOTIFICATION_EMAIL" `
    --capabilities CAPABILITY_NAMED_IAM `
    --region $REGION 2>&1

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: CloudFormation deployment failed!" -ForegroundColor Red
    Write-Host $deployResult -ForegroundColor Red
    Write-Host "" -ForegroundColor Yellow
    
    # Try to get more detailed error information
    Write-Host "Fetching detailed error information..." -ForegroundColor Yellow
    $failedEvents = aws cloudformation describe-stack-events `
        --stack-name $STACK_NAME `
        --region $REGION `
        --query 'StackEvents[?ResourceStatus==`CREATE_FAILED` || ResourceStatus==`UPDATE_FAILED`] | [0:3]' `
        --output json 2>&1 | ConvertFrom-Json
    
    if ($failedEvents -and $failedEvents.Count -gt 0) {
        Write-Host "" -ForegroundColor Red
        Write-Host "Failed Resource Events:" -ForegroundColor Red
        foreach ($event in $failedEvents) {
            Write-Host "  - $($event.LogicalResourceId) ($($event.ResourceType))" -ForegroundColor Red
            if ($event.ResourceStatusReason) {
                Write-Host "    Reason: $($event.ResourceStatusReason)" -ForegroundColor Yellow
            }
        }
        Write-Host ""
    }
    
    Write-Host "Common issues and solutions:" -ForegroundColor Yellow
    Write-Host "  - Insufficient IAM permissions (especially iam:PassRole)" -ForegroundColor Yellow
    Write-Host "    Solution: Ensure your IAM user has iam:PassRole permission for Lambda execution roles" -ForegroundColor Gray
    Write-Host "  - Resource name conflicts" -ForegroundColor Yellow
    Write-Host "    Solution: Delete the failed stack or use a different stack name" -ForegroundColor Gray
    Write-Host "  - Secrets Manager secret already exists" -ForegroundColor Yellow
    Write-Host "    Solution: Delete the existing secret or use a different stack name" -ForegroundColor Gray
    Write-Host "" -ForegroundColor Yellow
    Write-Host "To check detailed stack events: .\check_stack_events.ps1 -StackName $STACK_NAME -Region $REGION" -ForegroundColor Cyan
    Write-Host "To check stack status: aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION" -ForegroundColor Cyan
    Write-Host "To delete failed stack: aws cloudformation delete-stack --stack-name $STACK_NAME --region $REGION" -ForegroundColor Cyan
    exit 1
}

Write-Host "CloudFormation stack deployed successfully" -ForegroundColor Green

# Update Lambda function code (only if stack exists)
Write-Host "Updating Lambda function code..." -ForegroundColor Yellow
try {
    $LAMBDA_FUNCTION = aws cloudformation describe-stacks `
        --stack-name $STACK_NAME `
        --query 'Stacks[0].Outputs[?OutputKey==`TradingBotFunctionArn`].OutputValue' `
        --output text `
        --region $REGION 2>&1
    
    if ($LASTEXITCODE -eq 0 -and $LAMBDA_FUNCTION -and $LAMBDA_FUNCTION -notmatch "None") {
        # Extract function name from ARN
        $functionName = $LAMBDA_FUNCTION.Split(':')[-1]
        
        # Check file size - if over 50MB, use S3 upload instead
        $zipFile = Get-Item deployment.zip
        $fileSizeMB = [math]::Round($zipFile.Length / 1MB, 2)
        
        Write-Host "  Deployment package size: $fileSizeMB MB" -ForegroundColor Gray
        
        if ($zipFile.Length -gt 50MB) {
            Write-Host "  Package is large, uploading via S3..." -ForegroundColor Yellow
            
            # Upload to S3 first
            $s3Key = "lambda-code/$functionName-$(Get-Date -Format 'yyyyMMdd-HHmmss').zip"
            $s3Upload = aws s3 cp deployment.zip "s3://$DEPLOYMENT_BUCKET/$s3Key" --region $REGION 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                # Update function code from S3
                $updateResult = aws lambda update-function-code `
                    --function-name $functionName `
                    --s3-bucket $DEPLOYMENT_BUCKET `
                    --s3-key $s3Key `
                    --region $REGION 2>&1
                
                if ($LASTEXITCODE -eq 0) {
                    Write-Host "Lambda function code updated successfully via S3" -ForegroundColor Green
                } else {
                    Write-Host "WARNING: Failed to update Lambda function code from S3: $updateResult" -ForegroundColor Yellow
                    Write-Host "The function may have been created with placeholder code. You can update it manually later." -ForegroundColor Yellow
                }
            } else {
                Write-Host "WARNING: Failed to upload to S3: $s3Upload" -ForegroundColor Yellow
                Write-Host "Trying direct upload..." -ForegroundColor Yellow
                
                # Fallback to direct upload
                $updateResult = aws lambda update-function-code `
                    --function-name $functionName `
                    --zip-file fileb://deployment.zip `
                    --region $REGION 2>&1
                
                if ($LASTEXITCODE -eq 0) {
                    Write-Host "Lambda function code updated successfully" -ForegroundColor Green
                } else {
                    Write-Host "WARNING: Failed to update Lambda function code: $updateResult" -ForegroundColor Yellow
                    Write-Host "The function may have been created with placeholder code. You can update it manually later." -ForegroundColor Yellow
                }
            }
        } else {
            # Small file, use direct upload
            $updateResult = aws lambda update-function-code `
                --function-name $functionName `
                --zip-file fileb://deployment.zip `
                --region $REGION 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "Lambda function code updated successfully" -ForegroundColor Green
            } else {
                Write-Host "WARNING: Failed to update Lambda function code: $updateResult" -ForegroundColor Yellow
                Write-Host "The function may have been created with placeholder code. You can update it manually later." -ForegroundColor Yellow
            }
        }
    } else {
        Write-Host "WARNING: Could not get Lambda function ARN from stack outputs." -ForegroundColor Yellow
        Write-Host "The function may still be creating. Try updating manually later." -ForegroundColor Yellow
    }
} catch {
    Write-Host "WARNING: Could not update Lambda function code: $_" -ForegroundColor Yellow
    Write-Host "You can update it manually after the stack is fully created." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Deployment Summary" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check final stack status
$stackStatus = aws cloudformation describe-stacks `
    --stack-name $STACK_NAME `
    --query 'Stacks[0].StackStatus' `
    --output text `
    --region $REGION 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "Stack Status: $stackStatus" -ForegroundColor $(if ($stackStatus -eq "CREATE_COMPLETE" -or $stackStatus -eq "UPDATE_COMPLETE") { "Green" } else { "Yellow" })
    Write-Host ""
    
    if ($stackStatus -eq "CREATE_COMPLETE" -or $stackStatus -eq "UPDATE_COMPLETE") {
        Write-Host "✅ Deployment complete!" -ForegroundColor Green
        Write-Host ""
        # Get the actual Lambda function name from stack outputs
        $lambdaFunctionName = aws cloudformation describe-stacks `
            --stack-name $STACK_NAME `
            --query 'Stacks[0].Outputs[?OutputKey==`TradingBotFunctionArn`].OutputValue' `
            --output text `
            --region $REGION 2>&1
        
        if ($LASTEXITCODE -eq 0 -and $lambdaFunctionName -and $lambdaFunctionName -notmatch "None") {
            # Extract function name from ARN (format: arn:aws:lambda:region:account:function:name)
            $functionName = $lambdaFunctionName.Split(':')[-1]
        } else {
            # Fallback to expected naming convention
            $functionName = "$STACK_NAME-function"
        }
        
        Write-Host "Next steps:" -ForegroundColor Cyan
        Write-Host ('  1. Check CloudFormation stack: aws cloudformation describe-stacks --stack-name ' + $STACK_NAME)
        Write-Host ("  2. View Lambda logs: aws logs tail /aws/lambda/$functionName --follow")
        Write-Host ("  3. Test Lambda function: aws lambda invoke --function-name $functionName --payload `"{}`" output.json")
        Write-Host ('  4. Monitor in AWS Console: https://console.aws.amazon.com/lambda/home?region=' + $REGION)
    } else {
        Write-Host "⚠️  Stack is in status: $stackStatus" -ForegroundColor Yellow
        Write-Host "Check CloudFormation events for details:" -ForegroundColor Yellow
        Write-Host ("  aws cloudformation describe-stack-events --stack-name $STACK_NAME --region $REGION") -ForegroundColor Yellow
    }
} else {
    Write-Host "⚠️  Could not verify stack status. Check manually:" -ForegroundColor Yellow
    Write-Host ("  aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION") -ForegroundColor Yellow
}

# Cleanup
Remove-Item -Recurse -Force deploy_package -ErrorAction SilentlyContinue
Remove-Item deployment.zip -ErrorAction SilentlyContinue

