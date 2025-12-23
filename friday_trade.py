"""
One-time Friday trade execution script
Executes ~$500 purchases for each of the 5 ETFs before market close
"""

import os
import logging
import alpaca_trade_api as tradeapi
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Trading configuration
SYMBOLS = ['RSP', 'IWY', 'SPMO', 'PFF', 'VNQ']
TARGET_AMOUNT_PER_SYMBOL = 500  # Target $500 per symbol


def execute_friday_trades():
    """Execute Friday trades for ~$500 each symbol"""
    try:
        # Check if using live trading
        base_url = os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets')
        is_live = 'api.alpaca.markets' in base_url
        
        if is_live:
            logger.warning("=" * 60)
            logger.warning("⚠️  LIVE TRADING MODE - REAL MONEY WILL BE USED ⚠️")
            logger.warning("=" * 60)
            logger.info("")
        
        # Initialize Alpaca API
        api = tradeapi.REST(
            key_id=os.getenv('ALPACA_API_KEY'),
            secret_key=os.getenv('ALPACA_SECRET_KEY'),
            base_url=base_url,
            api_version='v2'
        )
        
        logger.info("=" * 60)
        logger.info("Friday Trade Execution")
        logger.info("=" * 60)
        logger.info(f"Execution Time: {datetime.now()}")
        logger.info("")
        
        # Check account
        account = api.get_account()
        logger.info(f"Account Status: {account.status}")
        logger.info(f"Account Type: {'LIVE' if is_live else 'PAPER'}")
        logger.info(f"Buying Power: ${float(account.buying_power):,.2f}")
        logger.info(f"Cash: ${float(account.cash):,.2f}")
        logger.info(f"Total Portfolio Value: ${float(account.portfolio_value):,.2f}")
        logger.info("")
        
        # Check if market is open
        clock = api.get_clock()
        logger.info(f"Market Status: {'OPEN' if clock.is_open else 'CLOSED'}")
        logger.info(f"Current Time: {clock.timestamp}")
        
        # Check if it's Friday and before market close
        now = datetime.now()
        is_friday = now.weekday() == 4  # 4 = Friday
        market_close_hour = 16  # 4 PM ET
        
        if not is_friday:
            logger.warning(f"⚠️  Today is {now.strftime('%A')}, not Friday")
            logger.warning("This script is designed to run on Fridays before market close")
        
        if not clock.is_open:
            logger.warning("⚠️  Market is currently CLOSED")
            logger.warning("Orders will be queued and executed when market opens")
            logger.info("")
        
        # Check if we have enough buying power
        total_needed = TARGET_AMOUNT_PER_SYMBOL * len(SYMBOLS)
        buying_power = float(account.buying_power)
        
        logger.info(f"Target trade amount: ${TARGET_AMOUNT_PER_SYMBOL} per symbol")
        logger.info(f"Total needed: ${total_needed:.2f}")
        logger.info(f"Available buying power: ${buying_power:,.2f}")
        logger.info("")
        
        if buying_power < total_needed:
            logger.error(f"❌ Insufficient buying power! Need ${total_needed:.2f}, have ${buying_power:,.2f}")
            logger.error("This could mean:")
            logger.error("  1. Funds are not yet settled")
            logger.error("  2. Account needs more funds")
            logger.error("  3. Funds are in margin account but not available for trading")
            return
        
        # Calculate and execute trades
        total_cost = 0
        orders_placed = []
        orders_failed = []
        
        logger.info(f"Placing orders for ~${TARGET_AMOUNT_PER_SYMBOL} per symbol:")
        logger.info("-" * 60)
        logger.info("")
        
        for symbol in SYMBOLS:
            try:
                # Get current price
                bars = api.get_latest_bar(symbol)
                if bars:
                    current_price = float(bars.c)
                else:
                    # Fallback to last trade
                    trade = api.get_latest_trade(symbol)
                    if trade:
                        current_price = float(trade.price)
                    else:
                        logger.error(f"❌ Could not get price for {symbol}")
                        orders_failed.append({'symbol': symbol, 'reason': 'Could not get price'})
                        continue
                
                # Calculate quantity (round down to whole shares)
                quantity = int(TARGET_AMOUNT_PER_SYMBOL / current_price)
                
                if quantity == 0:
                    logger.warning(f"⚠️  {symbol}: Price ${current_price:.2f} is too high for ${TARGET_AMOUNT_PER_SYMBOL} trade")
                    orders_failed.append({'symbol': symbol, 'reason': f'Price too high (${current_price:.2f})'})
                    continue
                
                cost = quantity * current_price
                total_cost += cost
                
                logger.info(f"{symbol}:")
                logger.info(f"  Current Price: ${current_price:.2f}")
                logger.info(f"  Quantity: {quantity} shares")
                logger.info(f"  Cost: ${cost:.2f} (target: ${TARGET_AMOUNT_PER_SYMBOL:.2f})")
                
                # Place order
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
                    'cost': cost,
                    'status': order.status
                })
                
                logger.info(f"  ✅ Order placed: {order.id} (Status: {order.status})")
                logger.info("")
                
            except Exception as e:
                error_msg = str(e)
                logger.error(f"❌ Error placing order for {symbol}: {error_msg}")
                orders_failed.append({'symbol': symbol, 'reason': error_msg})
                logger.info("")
        
        # Summary
        logger.info("=" * 60)
        logger.info("TRADE SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Successful Orders: {len(orders_placed)}")
        logger.info(f"Failed Orders: {len(orders_failed)}")
        logger.info(f"Total Estimated Cost: ${total_cost:.2f}")
        logger.info("")
        
        if orders_placed:
            logger.info("✅ Successfully Placed Orders:")
            for order_info in orders_placed:
                logger.info(f"  {order_info['symbol']}: {order_info['quantity']} shares @ ~${order_info['price']:.2f} = ${order_info['cost']:.2f}")
                logger.info(f"    Order ID: {order_info['order_id']} | Status: {order_info['status']}")
        
        if orders_failed:
            logger.info("")
            logger.warning("❌ Failed Orders:")
            for failed in orders_failed:
                logger.warning(f"  {failed['symbol']}: {failed['reason']}")
        
        logger.info("")
        logger.info("Check your Alpaca dashboard to see order status and fills")
        
        # Check order status after a brief delay
        if orders_placed:
            logger.info("")
            logger.info("Checking order status...")
            import time
            time.sleep(3)  # Wait 3 seconds for orders to process
            
            for order_info in orders_placed:
                try:
                    order_status = api.get_order(order_info['order_id'])
                    logger.info(f"  {order_info['symbol']}: {order_status.status} - Filled: {order_status.filled_qty}/{order_status.qty} shares")
                    if order_status.status == 'filled':
                        logger.info(f"    ✅ FILLED at ${float(order_status.filled_avg_price):.2f} per share")
                    elif order_status.status == 'rejected':
                        logger.error(f"    ❌ REJECTED: {order_status.reject_reason if hasattr(order_status, 'reject_reason') else 'Unknown reason'}")
                except Exception as e:
                    logger.warning(f"  Could not check status for {order_info['symbol']}: {e}")
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}", exc_info=True)
        logger.error("")
        logger.error("Troubleshooting:")
        logger.error("1. Check your .env file has correct API credentials")
        logger.error("2. Verify API keys are valid at https://app.alpaca.markets")
        logger.error("3. For live trading, ensure you're using: ALPACA_BASE_URL=https://api.alpaca.markets")
        logger.error("4. Check if funds are settled")


if __name__ == '__main__':
    execute_friday_trades()

