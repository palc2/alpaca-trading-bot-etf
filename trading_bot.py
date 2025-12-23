"""
Alpaca Trading Bot
Implements automated monthly trading strategy based on RSP price movements.
"""

import os
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import alpaca_trade_api as tradeapi
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Trading configuration
SYMBOLS = ['RSP', 'IWY', 'SPMO', 'PFF', 'VNQ']
RSP_SYMBOL = 'RSP'
STATE_FILE = 'trading_state.json'
ACCOUNT_CASH_PERCENTAGE = float(os.getenv('ACCOUNT_CASH_PERCENTAGE', '0.95'))


class TradingState:
    """Manages monthly trading state"""
    
    def __init__(self):
        self.current_month = datetime.now().month
        self.current_year = datetime.now().year
        self.purchases_this_month = 0
        self.rsp_start_price = None
        self.first_purchase_triggered = False
        self.rsp_min_price = None  # Track lowest RSP price for -5% calculation
        self.last_rebalance_month = None
        self.last_rebalance_year = None
        self.five_percent_decline_triggered = False  # Track if -5% decline has been used
        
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


class TradingBot:
    """Main trading bot implementation"""
    
    def __init__(self):
        # Check if environment variables are set
        api_key = os.getenv('ALPACA_API_KEY')
        secret_key = os.getenv('ALPACA_SECRET_KEY')
        
        if not api_key or not secret_key:
            error_msg = (
                "❌ ERROR: Alpaca API credentials not found!\n"
                "Please set up your .env file with:\n"
                "  ALPACA_API_KEY=your_api_key\n"
                "  ALPACA_SECRET_KEY=your_secret_key\n"
                "  ALPACA_BASE_URL=https://paper-api.alpaca.markets\n\n"
                "You can run 'python setup_env.py' to set this up interactively,\n"
                "or create .env manually from ENV_TEMPLATE.txt"
            )
            logger.error(error_msg)
            raise ValueError("Missing Alpaca API credentials. Please configure .env file.")
        
        # Initialize Alpaca API
        self.api = tradeapi.REST(
            key_id=api_key,
            secret_key=secret_key,
            base_url=os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets'),
            api_version='v2'
        )
        
        # Test API connection
        try:
            account = self.api.get_account()
            logger.info(f"✅ Successfully connected to Alpaca API")
            logger.info(f"   Account Status: {account.status}")
            logger.info(f"   Trading Blocked: {account.trading_blocked}")
        except Exception as e:
            error_msg = (
                f"❌ ERROR: Failed to authenticate with Alpaca API!\n"
                f"Error: {e}\n\n"
                f"This usually means:\n"
                f"  1. Your API keys are incorrect\n"
                f"  2. You're using the wrong base URL (paper vs live)\n"
                f"  3. Your API keys don't have the right permissions\n\n"
                f"Please verify your credentials in the .env file and try again."
            )
            logger.error(error_msg)
            raise
        
        # Load or create trading state
        self.state = self._load_state()
        
        logger.info(f"Trading Bot initialized. Current month: {self.state.current_month}/{self.state.current_year}")
        logger.info(f"Purchases this month: {self.state.purchases_this_month}")
    
    def _load_state(self) -> TradingState:
        """Load trading state from file"""
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    state = TradingState.from_dict(data)
                    logger.info(f"Loaded state from {STATE_FILE}")
                    return state
            except Exception as e:
                logger.error(f"Error loading state: {e}")
        
        return TradingState()
    
    def _save_state(self):
        """Save trading state to file"""
        try:
            with open(STATE_FILE, 'w') as f:
                json.dump(self.state.to_dict(), f, indent=2)
            logger.debug("State saved successfully")
        except Exception as e:
            logger.error(f"Error saving state: {e}")
    
    def _check_new_month(self):
        """Check if we've entered a new month and reset state if needed"""
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        if (current_month != self.state.current_month or 
            current_year != self.state.current_year):
            logger.info(f"New month detected: {current_month}/{current_year}")
            self.state.reset_for_new_month()
            self._save_state()
    
    def _get_third_friday(self, year: int, month: int) -> datetime:
        """Calculate the third Friday of a given month"""
        # Find the first day of the month
        first_day = datetime(year, month, 1)
        # Find the first Friday
        days_until_friday = (4 - first_day.weekday()) % 7
        if days_until_friday == 0:
            days_until_friday = 7
        first_friday = first_day + timedelta(days=days_until_friday)
        # Third Friday is 14 days after first Friday
        third_friday = first_friday + timedelta(days=14)
        return third_friday
    
    def _is_market_open(self) -> bool:
        """Check if market is currently open"""
        try:
            clock = self.api.get_clock()
            return clock.is_open
        except Exception as e:
            error_str = str(e)
            # Check for authentication errors
            if '401' in error_str or 'Unauthorized' in error_str:
                logger.error(
                    f"❌ Authentication error checking market status: {e}\n"
                    f"Please verify your API credentials in the .env file."
                )
                raise  # Re-raise auth errors so they're not silently ignored
            logger.error(f"Error checking market status: {e}")
            return False
    
    def _get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        try:
            bars = self.api.get_latest_bar(symbol)
            if bars:
                return float(bars.c)
            # Fallback to last trade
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
                self._save_state()
    
    def _check_rsp_decline(self) -> Tuple[bool, bool]:
        """
        Check RSP decline conditions
        Returns: (is_1_percent_decline, is_5_percent_decline)
        """
        if self.state.rsp_start_price is None:
            return False, False
        
        current_price = self._get_current_price(RSP_SYMBOL)
        if current_price is None:
            return False, False
        
        # Update minimum price
        if self.state.rsp_min_price is None or current_price < self.state.rsp_min_price:
            self.state.rsp_min_price = current_price
        
        # Calculate declines from start of month
        decline_1_percent = ((current_price - self.state.rsp_start_price) / self.state.rsp_start_price) <= -0.01
        decline_5_percent = ((self.state.rsp_min_price - self.state.rsp_start_price) / self.state.rsp_start_price) <= -0.05
        
        return decline_1_percent, decline_5_percent
    
    def _should_trigger_first_purchase(self) -> bool:
        """Check if first purchase condition is met"""
        # Condition 1: RSP declined -1% for first time this month
        decline_1_percent, _ = self._check_rsp_decline()
        if decline_1_percent and not self.state.first_purchase_triggered:
            logger.info("Condition 1 met: RSP declined -1% for first time this month")
            return True
        
        # Condition 2: Third Friday of month (before market close)
        now = datetime.now()
        third_friday = self._get_third_friday(now.year, now.month)
        
        # Check if it's the third Friday and before market close
        if (now.date() == third_friday.date() and 
            not self.state.first_purchase_triggered):
            # Check if market is still open or closing soon
            if self._is_market_open() or now.hour < 16:  # Before 4 PM ET
                logger.info("Condition 2 met: Third Friday of month, triggering purchase")
                return True
        
        return False
    
    def _should_trigger_second_purchase(self) -> bool:
        """Check if second/third purchase condition is met (-5% decline)"""
        if not self.state.first_purchase_triggered:
            return False
        
        if self.state.purchases_this_month >= 3:
            return False
        
        # Check if we've already used the -5% decline trigger
        # For second purchase, we allow it. For third, we need to check if it's a new decline
        _, decline_5_percent = self._check_rsp_decline()
        if decline_5_percent:
            # For second purchase (purchases_this_month == 1), allow if not yet triggered
            if self.state.purchases_this_month == 1 and not self.state.five_percent_decline_triggered:
                logger.info("Condition 3 met: RSP declined -5% and first purchase occurred (second purchase)")
                return True
            # For third purchase, we'd need a further decline (e.g., -10% or another -5% from current)
            # For simplicity, we'll allow third purchase if RSP is still at -5% or worse
            # and we haven't exceeded the limit
            elif self.state.purchases_this_month == 2:
                # Allow third purchase if still at -5% decline (could be same or worse)
                logger.info("Condition met: RSP at -5% decline, triggering third purchase")
                return True
        
        return False
    
    def _calculate_order_quantities(self, cash_amount: float) -> Dict[str, int]:
        """Calculate equal quantities for each symbol"""
        quantities = {}
        
        for symbol in SYMBOLS:
            price = self._get_current_price(symbol)
            if price and price > 0:
                # Equal allocation per symbol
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
            # Get account info
            account = self.api.get_account()
            cash_available = float(account.cash)
            cash_to_use = cash_available * ACCOUNT_CASH_PERCENTAGE
            
            logger.info(f"Executing purchase #{purchase_number}")
            logger.info(f"Available cash: ${cash_available:.2f}")
            logger.info(f"Cash to use: ${cash_to_use:.2f}")
            
            # Calculate quantities
            quantities = self._calculate_order_quantities(cash_to_use)
            
            # Place orders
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
                self._save_state()
                logger.info(f"Purchase #{purchase_number} completed. Total purchases this month: {self.state.purchases_this_month}")
            else:
                logger.warning("No orders were placed")
                
        except Exception as e:
            logger.error(f"Error executing purchase: {e}")
    
    def _rebalance_portfolio(self):
        """Rebalance portfolio to equal distribution in August"""
        try:
            now = datetime.now()
            if now.month != 8:  # August
                return
            
            if (self.state.last_rebalance_month == now.month and 
                self.state.last_rebalance_year == now.year):
                logger.info("Already rebalanced this August")
                return
            
            logger.info("Rebalancing portfolio for August...")
            
            # Get current positions
            positions = self.api.list_positions()
            position_dict = {pos.symbol: pos for pos in positions if pos.symbol in SYMBOLS}
            
            # Calculate total portfolio value
            account = self.api.get_account()
            portfolio_value = float(account.portfolio_value)
            target_value_per_symbol = portfolio_value / len(SYMBOLS)
            
            # Calculate target quantities
            target_quantities = {}
            for symbol in SYMBOLS:
                price = self._get_current_price(symbol)
                if price and price > 0:
                    target_quantities[symbol] = int(target_value_per_symbol / price)
                else:
                    logger.warning(f"Could not get price for {symbol}")
                    target_quantities[symbol] = 0
            
            # Execute rebalancing trades
            for symbol in SYMBOLS:
                current_pos = position_dict.get(symbol)
                current_qty = int(float(current_pos.qty)) if current_pos else 0
                target_qty = target_quantities.get(symbol, 0)
                
                qty_diff = target_qty - current_qty
                
                if qty_diff > 0:
                    # Buy more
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
                    # Sell excess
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
            self._save_state()
            logger.info("Portfolio rebalancing completed")
            
        except Exception as e:
            logger.error(f"Error rebalancing portfolio: {e}")
    
    def run(self):
        """Main execution loop"""
        logger.info("Starting trading bot...")
        
        # Check for new month
        self._check_new_month()
        
        # Check if market is open
        if not self._is_market_open():
            logger.info("Market is closed. Skipping execution.")
            return
        
        # Initialize monthly tracking
        self._initialize_monthly_tracking()
        
        # Check rebalancing (August)
        self._rebalance_portfolio()
        
        # Check purchase conditions
        if self.state.purchases_this_month < 3:
            # Check first purchase condition
            if not self.state.first_purchase_triggered:
                if self._should_trigger_first_purchase():
                    self._execute_purchase(1)
            
            # Check second purchase condition
            elif self.state.purchases_this_month == 1:
                if self._should_trigger_second_purchase():
                    self._execute_purchase(2)
            
            # Check third purchase condition (same as second, but for third purchase)
            elif self.state.purchases_this_month == 2:
                if self._should_trigger_second_purchase():
                    self._execute_purchase(3)
        
        logger.info("Trading bot execution completed")


def main():
    """Main entry point"""
    try:
        bot = TradingBot()
        bot.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)


if __name__ == '__main__':
    main()

