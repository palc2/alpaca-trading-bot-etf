"""
Helper script to create .env file interactively
"""

import os

def create_env_file():
    """Create .env file with user input"""
    print("=" * 60)
    print("Alpaca Trading Bot - Environment Setup")
    print("=" * 60)
    print("\nThis script will help you create your .env configuration file.")
    print("\nYou can get your API keys from:")
    print("  Paper Trading: https://app.alpaca.markets/paper/dashboard/overview")
    print("  Live Trading:  https://app.alpaca.markets/dashboard/overview")
    print("\n⚠️  Start with Paper Trading for testing!")
    print()
    
    api_key = input("Enter your Alpaca API Key: ").strip()
    secret_key = input("Enter your Alpaca Secret Key: ").strip()
    
    print("\nSelect environment:")
    print("1. Paper Trading (recommended for testing)")
    print("2. Live Trading (⚠️  use real money)")
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "2":
        base_url = "https://api.alpaca.markets"
        print("\n⚠️  WARNING: You selected LIVE TRADING!")
        confirm = input("Are you sure? (yes/no): ").strip().lower()
        if confirm != "yes":
            print("Switching to Paper Trading for safety...")
            base_url = "https://paper-api.alpaca.markets"
    else:
        base_url = "https://paper-api.alpaca.markets"
    
    cash_percentage = input("\nCash percentage to use per purchase (default 0.95): ").strip()
    cash_percentage = cash_percentage if cash_percentage else "0.95"
    
    log_level = input("Log level (DEBUG/INFO/WARNING/ERROR, default INFO): ").strip().upper()
    log_level = log_level if log_level in ["DEBUG", "INFO", "WARNING", "ERROR"] else "INFO"
    
    env_content = f"""# Alpaca API Credentials
ALPACA_API_KEY={api_key}
ALPACA_SECRET_KEY={secret_key}
ALPACA_BASE_URL={base_url}

# Trading Configuration
ACCOUNT_CASH_PERCENTAGE={cash_percentage}
LOG_LEVEL={log_level}
"""
    
    env_file = ".env"
    if os.path.exists(env_file):
        overwrite = input(f"\n{env_file} already exists. Overwrite? (yes/no): ").strip().lower()
        if overwrite != "yes":
            print("Cancelled. .env file not modified.")
            return
    
    with open(env_file, 'w') as f:
        f.write(env_content)
    
    print(f"\n✅ Successfully created {env_file}")
    print("\nNext steps:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Test the bot: python trading_bot.py")
    print("3. Run scheduler: python scheduler.py")


if __name__ == '__main__':
    try:
        create_env_file()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled.")
    except Exception as e:
        print(f"\nError: {e}")

