"""
Scheduler script to run the trading bot periodically.
Can be run as a cron job or scheduled task.
"""

import time
import schedule
import logging
from trading_bot import TradingBot

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_bot():
    """Execute the trading bot"""
    try:
        logger.info("=" * 50)
        logger.info("Running scheduled trading bot execution")
        logger.info("=" * 50)
        bot = TradingBot()
        bot.run()
        logger.info("Scheduled execution completed")
    except Exception as e:
        logger.error(f"Error in scheduled execution: {e}", exc_info=True)


def main():
    """Main scheduler loop"""
    logger.info("Starting trading bot scheduler...")
    
    # Schedule bot to run every 5 minutes during market hours
    # The bot itself checks if market is open, so this is safe
    schedule.every(5).minutes.do(run_bot)
    
    # Also run once at market open (9:30 AM ET) and before close (3:45 PM ET)
    schedule.every().day.at("09:30").do(run_bot)
    schedule.every().day.at("15:45").do(run_bot)
    
    logger.info("Scheduler configured. Bot will run:")
    logger.info("  - Every 5 minutes")
    logger.info("  - At 9:30 AM ET (market open)")
    logger.info("  - At 3:45 PM ET (before market close)")
    logger.info("Press Ctrl+C to stop")
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")


if __name__ == '__main__':
    main()

