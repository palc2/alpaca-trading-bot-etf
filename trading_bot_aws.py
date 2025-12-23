"""
Alpaca Trading Bot - AWS Lambda Compatible Version
Uses S3 for state management instead of local files
"""

import os
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, List, List
import alpaca_trade_api as tradeapi
import boto3
from botocore.exceptions import ClientError

# Configure logging for Lambda
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Trading configuration
SYMBOLS = ['RSP', 'IWY', 'SPMO', 'PFF', 'VNQ']
RSP_SYMBOL = 'RSP'
S3_BUCKET = os.getenv('S3_STATE_BUCKET', 'alpaca-trading-bot-state')
S3_STATE_KEY = 'trading_state.json'
ACCOUNT_CASH_PERCENTAGE = float(os.getenv('ACCOUNT_CASH_PERCENTAGE', '0.95'))


class TradingState:
    """Manages monthly trading state"""
    
    def __init__(self):
        self.current_month = datetime.now().month
        self.current_year = datetime.now().year
        self.purchases_this_month = 0
        self.rsp_start_price = None
        self.first_purchase_triggered = False
        self.rsp_min_price = None
        self.last_rebalance_month = None
        self.last_rebalance_year = None
        self.five_percent_decline_triggered = False
        
    def to_dict(self):
        return {
            'current_month': self.current_month,
            'current_year': self.current_year,
            'purchases_this_month': self.purchases_this_month,
            'rsp_start_price': self.rsp_start_price,
            'first_purchase_triggered': self.first_purchase_triggered,
            'rsp_min_price': self.rsp_min_price,
            'last_rebalance_month': self.last_rebalance_month,
            'last_rebalance_year': self.last_rebalance_year,
            'five_percent_decline_triggered': self.five_percent_decline_triggered
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        state = cls()
        state.current_month = data.get('current_month', datetime.now().month)
        state.current_year = data.get('current_year', datetime.now().year)
        state.purchases_this_month = data.get('purchases_this_month', 0)
        state.rsp_start_price = data.get('rsp_start_price')
        state.first_purchase_triggered = data.get('first_purchase_triggered', False)
        state.rsp_min_price = data.get('rsp_min_price')
        state.last_rebalance_month = data.get('last_rebalance_month')
        state.last_rebalance_year = data.get('last_rebalance_year')
        state.five_percent_decline_triggered = data.get('five_percent_decline_triggered', False)
        return state
    
    def reset_for_new_month(self):
        """Reset state for a new month"""
        self.current_month = datetime.now().month
        self.current_year = datetime.now().year
        self.purchases_this_month = 0
        self.rsp_start_price = None
        self.first_purchase_triggered = False
        self.rsp_min_price = None
        self.five_percent_decline_triggered = False


class S3StateManager:
    """Manages trading state in S3"""
    
    def __init__(self, bucket: str, key: str):
        self.bucket = bucket
        self.key = key
        self.s3 = boto3.client('s3')
    
    def load_state(self) -> TradingState:
        """Load trading state from S3"""
        try:
            response = self.s3.get_object(Bucket=self.bucket, Key=self.key)
            data = json.loads(response['Body'].read().decode('utf-8'))
            state = TradingState.from_dict(data)
            logger.info(f"Loaded state from S3: s3://{self.bucket}/{self.key}")
            return state
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                logger.info("No existing state found in S3, creating new state")
                return TradingState()
            else:
                logger.error(f"Error loading state from S3: {e}")
                return TradingState()
        except Exception as e:
            logger.error(f"Error loading state from S3: {e}")
            return TradingState()
    
    def save_state(self, state: TradingState):
        """Save trading state to S3"""
        try:
            data = json.dumps(state.to_dict(), indent=2)
            self.s3.put_object(
                Bucket=self.bucket,
                Key=self.key,
                Body=data.encode('utf-8'),
                ContentType='application/json'
            )
            logger.info(f"Saved state to S3: s3://{self.bucket}/{self.key}")
        except Exception as e:
            logger.error(f"Error saving state to S3: {e}")


class TradingBot:
    """Main trading bot implementation for AWS Lambda"""
    
    def __init__(self):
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
                base_url = secret_data.get('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets')
            except Exception as e:
                logger.error(f"Error loading secret from Secrets Manager: {e}")
                raise
        else:
            # Fallback to environment variables
            api_key = os.getenv('ALPACA_API_KEY')
            secret_key = os.getenv('ALPACA_SECRET_KEY')
            base_url = os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets')
        
        if not api_key or not secret_key:
            raise ValueError("Missing ALPACA_API_KEY or ALPACA_SECRET_KEY")
        
        # Initialize Alpaca API
        self.api = tradeapi.REST(
            key_id=api_key,
            secret_key=secret_key,
            base_url=base_url,
            api_version='v2'
        )
        
        # Initialize S3 state manager
        self.state_manager = S3StateManager(S3_BUCKET, S3_STATE_KEY)
        self.state = self.state_manager.load_state()
        
        logger.info(f"Trading Bot initialized. Current month: {self.state.current_month}/{self.state.current_year}")
        logger.info(f"Purchases this month: {self.state.purchases_this_month}")
    
    def _check_new_month(self):
        """Check if we've entered a new month and reset state if needed"""
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        if (current_month != self.state.current_month or 
            current_year != self.state.current_year):
            logger.info(f"New month detected: {current_month}/{current_year}")
            self.state.reset_for_new_month()
            self.state_manager.save_state(self.state)
    
    def _get_third_friday(self, year: int, month: int) -> datetime:
        """Calculate the third Friday of a given month"""
        first_day = datetime(year, month, 1)
        days_until_friday = (4 - first_day.weekday()) % 7
        if days_until_friday == 0:
            days_until_friday = 7
        first_friday = first_day + timedelta(days=days_until_friday)
        third_friday = first_friday + timedelta(days=14)
        return third_friday
    
    def _is_market_open(self) -> bool:
        """Check if market is currently open"""
        try:
            clock = self.api.get_clock()
            return clock.is_open
        except Exception as e:
            logger.error(f"Error checking market status: {e}")
            return False
    
    def _get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        try:
            bars = self.api.get_latest_bar(symbol)
            if bars:
                return float(bars.c)
            trade = self.api.get_latest_trade(symbol)
            if trade:
                return float(trade.price)
            return None
        except Exception as e:
            logger.error(f"Error getting price for {symbol}: {e}")
            return None
    
    def _initialize_monthly_tracking(self):
        """Initialize RSP price tracking at start of month"""
        if self.state.rsp_start_price is None:
            rsp_price = self._get_current_price(RSP_SYMBOL)
            if rsp_price:
                self.state.rsp_start_price = rsp_price
                self.state.rsp_min_price = rsp_price
                logger.info(f"Initialized RSP tracking. Start price: ${rsp_price:.2f}")
                self.state_manager.save_state(self.state)
    
    def _check_rsp_decline(self) -> Tuple[bool, bool]:
        """Check RSP decline conditions"""
        if self.state.rsp_start_price is None:
            return False, False
        
        current_price = self._get_current_price(RSP_SYMBOL)
        if current_price is None:
            return False, False
        
        if self.state.rsp_min_price is None or current_price < self.state.rsp_min_price:
            self.state.rsp_min_price = current_price
        
        decline_1_percent = ((current_price - self.state.rsp_start_price) / self.state.rsp_start_price) <= -0.01
        decline_5_percent = ((self.state.rsp_min_price - self.state.rsp_start_price) / self.state.rsp_start_price) <= -0.05
        
        return decline_1_percent, decline_5_percent
    
    def _should_trigger_first_purchase(self) -> bool:
        """Check if first purchase condition is met"""
        decline_1_percent, _ = self._check_rsp_decline()
        if decline_1_percent and not self.state.first_purchase_triggered:
            logger.info("Condition 1 met: RSP declined -1% for first time this month")
            return True
        
        now = datetime.now()
        third_friday = self._get_third_friday(now.year, now.month)
        
        if (now.date() == third_friday.date() and 
            not self.state.first_purchase_triggered):
            if self._is_market_open() or now.hour < 16:
                logger.info("Condition 2 met: Third Friday of month, triggering purchase")
                return True
        
        return False
    
    def _should_trigger_second_purchase(self) -> bool:
        """Check if second/third purchase condition is met"""
        if not self.state.first_purchase_triggered:
            return False
        
        if self.state.purchases_this_month >= 3:
            return False
        
        _, decline_5_percent = self._check_rsp_decline()
        if decline_5_percent:
            if self.state.purchases_this_month == 1 and not self.state.five_percent_decline_triggered:
                logger.info("Condition 3 met: RSP declined -5% and first purchase occurred (second purchase)")
                return True
            elif self.state.purchases_this_month == 2:
                logger.info("Condition met: RSP at -5% decline, triggering third purchase")
                return True
        
        return False
    
    def _calculate_order_quantities(self, cash_amount: float) -> Dict[str, int]:
        """Calculate equal quantities for each symbol"""
        quantities = {}
        
        for symbol in SYMBOLS:
            price = self._get_current_price(symbol)
            if price and price > 0:
                symbol_cash = cash_amount / len(SYMBOLS)
                quantity = int(symbol_cash / price)
                quantities[symbol] = quantity
            else:
                logger.warning(f"Could not get price for {symbol}, skipping")
                quantities[symbol] = 0
        
        return quantities
    
    def _execute_purchase(self, purchase_number: int):
        """Execute a purchase order for all symbols"""
        try:
            account = self.api.get_account()
            cash_available = float(account.cash)
            cash_to_use = cash_available * ACCOUNT_CASH_PERCENTAGE
            
            logger.info(f"Executing purchase #{purchase_number}")
            logger.info(f"Available cash: ${cash_available:.2f}")
            logger.info(f"Cash to use: ${cash_to_use:.2f}")
            
            quantities = self._calculate_order_quantities(cash_to_use)
            
            orders = []
            for symbol, qty in quantities.items():
                if qty > 0:
                    try:
                        order = self.api.submit_order(
                            symbol=symbol,
                            qty=qty,
                            side='buy',
                            type='market',
                            time_in_force='day'
                        )
                        orders.append(order)
                        logger.info(f"Placed order: {qty} shares of {symbol}")
                    except Exception as e:
                        logger.error(f"Error placing order for {symbol}: {e}")
                else:
                    logger.warning(f"Skipping {symbol} - insufficient funds or invalid price")
            
            if orders:
                self.state.purchases_this_month += 1
                if purchase_number == 1:
                    self.state.first_purchase_triggered = True
                if purchase_number == 2:
                    self.state.five_percent_decline_triggered = True
                self.state_manager.save_state(self.state)
                logger.info(f"Purchase #{purchase_number} completed. Total purchases this month: {self.state.purchases_this_month}")
                
                # Send email notification
                self._send_trade_notification(purchase_number, orders, cash_to_use)
            else:
                logger.warning("No orders were placed")
                
        except Exception as e:
            logger.error(f"Error executing purchase: {e}")
    
    def _rebalance_portfolio(self):
        """Rebalance portfolio to equal distribution in August"""
        try:
            now = datetime.now()
            if now.month != 8:
                return
            
            if (self.state.last_rebalance_month == now.month and 
                self.state.last_rebalance_year == now.year):
                logger.info("Already rebalanced this August")
                return
            
            logger.info("Rebalancing portfolio for August...")
            
            positions = self.api.list_positions()
            position_dict = {pos.symbol: pos for pos in positions if pos.symbol in SYMBOLS}
            
            account = self.api.get_account()
            portfolio_value = float(account.portfolio_value)
            target_value_per_symbol = portfolio_value / len(SYMBOLS)
            
            target_quantities = {}
            for symbol in SYMBOLS:
                price = self._get_current_price(symbol)
                if price and price > 0:
                    target_quantities[symbol] = int(target_value_per_symbol / price)
                else:
                    logger.warning(f"Could not get price for {symbol}")
                    target_quantities[symbol] = 0
            
            for symbol in SYMBOLS:
                current_pos = position_dict.get(symbol)
                current_qty = int(float(current_pos.qty)) if current_pos else 0
                target_qty = target_quantities.get(symbol, 0)
                
                qty_diff = target_qty - current_qty
                
                if qty_diff > 0:
                    try:
                        order = self.api.submit_order(
                            symbol=symbol,
                            qty=qty_diff,
                            side='buy',
                            type='market',
                            time_in_force='day'
                        )
                        logger.info(f"Rebalancing: Buying {qty_diff} shares of {symbol}")
                    except Exception as e:
                        logger.error(f"Error rebalancing {symbol} (buy): {e}")
                elif qty_diff < 0:
                    try:
                        order = self.api.submit_order(
                            symbol=symbol,
                            qty=abs(qty_diff),
                            side='sell',
                            type='market',
                            time_in_force='day'
                        )
                        logger.info(f"Rebalancing: Selling {abs(qty_diff)} shares of {symbol}")
                    except Exception as e:
                        logger.error(f"Error rebalancing {symbol} (sell): {e}")
            
            self.state.last_rebalance_month = now.month
            self.state.last_rebalance_year = now.year
            self.state_manager.save_state(self.state)
            logger.info("Portfolio rebalancing completed")
            
        except Exception as e:
            logger.error(f"Error rebalancing portfolio: {e}")
    
    def run(self):
        """Main execution loop"""
        logger.info("Starting trading bot...")
        
        self._check_new_month()
        
        if not self._is_market_open():
            logger.info("Market is closed. Skipping execution.")
            return
        
        self._initialize_monthly_tracking()
        self._rebalance_portfolio()
        
        if self.state.purchases_this_month < 3:
            if not self.state.first_purchase_triggered:
                if self._should_trigger_first_purchase():
                    self._execute_purchase(1)
            
            elif self.state.purchases_this_month == 1:
                if self._should_trigger_second_purchase():
                    self._execute_purchase(2)
            
            elif self.state.purchases_this_month == 2:
                if self._should_trigger_second_purchase():
                    self._execute_purchase(3)
        
        logger.info("Trading bot execution completed")


def lambda_handler(event, context):
    """AWS Lambda handler function"""
    try:
        bot = TradingBot()
        bot.run()
        return {
            'statusCode': 200,
            'body': json.dumps('Trading bot executed successfully')
        }
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps(f'Error: {str(e)}')
        }

