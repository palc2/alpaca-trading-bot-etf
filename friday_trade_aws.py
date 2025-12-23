"""
Friday Trade Execution - AWS Lambda Compatible
One-time Friday trade execution for ~$500 per symbol
"""

import os
import logging
import json
from datetime import datetime
import alpaca_trade_api as tradeapi

# Configure logging for Lambda
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Trading configuration
SYMBOLS = ['RSP', 'IWY', 'SPMO', 'PFF', 'VNQ']
TARGET_AMOUNT_PER_SYMBOL = 500


def lambda_handler(event, context):
    """AWS Lambda handler for Friday trade execution"""
    try:
        # Get API credentials from Secrets Manager or environment variables
        secret_name = os.getenv('SECRET_NAME')
        
        if secret_name:
            # Load from Secrets Manager
            import boto3
            secrets_client = boto3.client('secretsmanager')
            try:
                secret_response = secrets_client.get_secret_value(SecretId=secret_name)
                secret_data = json.loads(secret_response['SecretString'])
                api_key = secret_data.get('ALPACA_API_KEY')
                secret_key = secret_data.get('ALPACA_SECRET_KEY')
                base_url = secret_data.get('ALPACA_BASE_URL', 'https://api.alpaca.markets')
            except Exception as e:
                logger.error(f"Error loading secret from Secrets Manager: {e}")
                raise
        else:
            # Fallback to environment variables
            api_key = os.getenv('ALPACA_API_KEY')
            secret_key = os.getenv('ALPACA_SECRET_KEY')
            base_url = os.getenv('ALPACA_BASE_URL', 'https://api.alpaca.markets')
        
        if not api_key or not secret_key:
            raise ValueError("Missing ALPACA_API_KEY or ALPACA_SECRET_KEY")
        
        # Initialize Alpaca API
        api = tradeapi.REST(
            key_id=api_key,
            secret_key=secret_key,
            base_url=base_url,
            api_version='v2'
        )
        
        logger.info("=" * 60)
        logger.info("Friday Trade Execution")
        logger.info("=" * 60)
        
        # Check account
        account = api.get_account()
        buying_power = float(account.buying_power)
        total_needed = TARGET_AMOUNT_PER_SYMBOL * len(SYMBOLS)
        
        logger.info(f"Buying Power: ${buying_power:,.2f}")
        logger.info(f"Total Needed: ${total_needed:.2f}")
        
        if buying_power < total_needed:
            error_msg = f"Insufficient buying power: ${buying_power:.2f} < ${total_needed:.2f}"
            logger.error(error_msg)
            return {
                'statusCode': 400,
                'body': json.dumps({'error': error_msg})
            }
        
        # Check market status
        clock = api.get_clock()
        logger.info(f"Market Status: {'OPEN' if clock.is_open else 'CLOSED'}")
        
        # Execute trades
        orders_placed = []
        total_cost = 0
        
        for symbol in SYMBOLS:
            try:
                bars = api.get_latest_bar(symbol)
                current_price = float(bars.c) if bars else float(api.get_latest_trade(symbol).price)
                
                quantity = int(TARGET_AMOUNT_PER_SYMBOL / current_price)
                if quantity == 0:
                    logger.warning(f"{symbol}: Price too high (${current_price:.2f})")
                    continue
                
                cost = quantity * current_price
                total_cost += cost
                
                order = api.submit_order(
                    symbol=symbol,
                    qty=quantity,
                    side='buy',
                    type='market',
                    time_in_force='day'
                )
                
                orders_placed.append({
                    'symbol': symbol,
                    'order_id': order.id,
                    'quantity': quantity,
                    'price': current_price,
                    'cost': cost
                })
                
                logger.info(f"{symbol}: {quantity} shares @ ${current_price:.2f} = ${cost:.2f} (Order: {order.id})")
                
            except Exception as e:
                logger.error(f"Error placing order for {symbol}: {e}")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Friday trades executed',
                'orders_placed': len(orders_placed),
                'total_cost': total_cost,
                'orders': orders_placed
            })
        }
        
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

