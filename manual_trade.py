"""
Manual trade execution script
Executes $500 purchases for each of the 5 ETFs
"""

import os
import logging
import alpaca_trade_api as tradeapi
from dotenv import load_dotenv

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
TRADE_AMOUNT_PER_SYMBOL = 500  # $500 per symbol


def execute_manual_trades():
    """Execute manual trades for $500 each symbol"""
    try:
        # Initialize Alpaca API
        api = tradeapi.REST(
            key_id=os.getenv('ALPACA_API_KEY'),
            secret_key=os.getenv('ALPACA_SECRET_KEY'),
            base_url=os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets'),
            api_version='v2'
        )
        
        logger.info("=" * 60)
        logger.info("Manual Trade Execution")
        logger.info("=" * 60)
        
        # Check account
        account = api.get_account()
        logger.info(f"Account Status: {account.status}")
        logger.info(f"Buying Power: ${float(account.buying_power):,.2f}")
        logger.info(f"Cash: ${float(account.cash):,.2f}")
        logger.info(f"Total Portfolio Value: ${float(account.portfolio_value):,.2f}")
        logger.info("")
        
        # Check if market is open
        clock = api.get_clock()
        logger.info(f"Market Status: {'OPEN' if clock.is_open else 'CLOSED'}")
        logger.info(f"Current Time: {clock.timestamp}")
        logger.info("")
        
        if not clock.is_open:
            logger.warning("⚠️  Market is currently CLOSED")
            logger.warning("Orders will be queued and executed when market opens")
            logger.warning("Continue anyway? (This is normal for after-hours)")
            logger.info("")
        
        # Calculate and execute trades
        total_cost = 0
        orders_placed = []
        
        logger.info(f"Placing orders for ${TRADE_AMOUNT_PER_SYMBOL} per symbol:")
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
                        continue
                
                # Calculate quantity (round down to whole shares)
                quantity = int(TRADE_AMOUNT_PER_SYMBOL / current_price)
                cost = quantity * current_price
                total_cost += cost
                
                logger.info(f"{symbol}:")
                logger.info(f"  Current Price: ${current_price:.2f}")
                logger.info(f"  Quantity: {quantity} shares")
                logger.info(f"  Cost: ${cost:.2f}")
                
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
                    'cost': cost
                })
                
                logger.info(f"  ✅ Order placed: {order.id}")
                logger.info("")
                
            except Exception as e:
                logger.error(f"❌ Error placing order for {symbol}: {e}")
                logger.info("")
        
        # Summary
        logger.info("=" * 60)
        logger.info("TRADE SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Total Orders Placed: {len(orders_placed)}")
        logger.info(f"Total Estimated Cost: ${total_cost:.2f}")
        logger.info("")
        logger.info("Order Details:")
        for order_info in orders_placed:
            logger.info(f"  {order_info['symbol']}: {order_info['quantity']} shares @ ~${order_info['price']:.2f} = ${order_info['cost']:.2f} (Order ID: {order_info['order_id']})")
        logger.info("")
        logger.info("✅ Manual trades executed successfully!")
        logger.info("Check your Alpaca dashboard to see order status")
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}", exc_info=True)
        logger.error("\nTroubleshooting:")
        logger.error("1. Check your .env file has correct API credentials")
        logger.error("2. Verify API keys are valid at https://app.alpaca.markets")
        logger.error("3. Ensure you're using Paper Trading API URL for testing")


if __name__ == '__main__':
    execute_manual_trades()

