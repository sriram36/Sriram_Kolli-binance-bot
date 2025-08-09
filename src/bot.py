"""
Main Bot Interface for Binance Futures Trading Bot
"""
import sys
import argparse
import os
from typing import Dict, Any
from colorama import init, Fore, Style

# Initialize colorama for cross-platform colored output
init()

# Add the src directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from utils.config import Config, create_env_template
from utils.logger import get_logger
from utils.binance_client import get_binance_client
from utils.report_generator import generate_report

from market_orders import MarketOrderManager
from limit_orders import LimitOrderManager
from advanced.oco import OCOOrderManager
from advanced.twap import TWAPOrderManager
from advanced.grid import GridOrderManager
from advanced.stop_limit import StopLimitOrderManager

class TradingBot:
    """Main trading bot interface"""
    
    def __init__(self):
        self.logger = get_logger("TradingBot")
        self.client = None
        self.managers = {
            'market': MarketOrderManager(),
            'limit': LimitOrderManager(),
            'oco': OCOOrderManager(),
            'twap': TWAPOrderManager(),
            'grid': GridOrderManager(),
            'stop': StopLimitOrderManager()
        }
        
        self._initialize()
    
    def _initialize(self):
        """Initialize the trading bot"""
        try:
            # Check if API keys are configured
            if not Config.validate_api_keys():
                self.print_error("API keys not configured!")
                print("Please create a .env file with your Binance API credentials.")
                create_env_template()
                sys.exit(1)
            
            # Initialize client
            self.client = get_binance_client()
            self.print_success("Trading bot initialized successfully!")
            
        except Exception as e:
            self.print_error(f"Failed to initialize trading bot: {str(e)}")
            sys.exit(1)
    
    def print_success(self, message: str):
        """Print success message in green"""
        print(f"{Fore.GREEN}✓ {message}{Style.RESET_ALL}")
    
    def print_error(self, message: str):
        """Print error message in red"""
        print(f"{Fore.RED}✗ {message}{Style.RESET_ALL}")
    
    def print_warning(self, message: str):
        """Print warning message in yellow"""
        print(f"{Fore.YELLOW}⚠ {message}{Style.RESET_ALL}")
    
    def print_info(self, message: str):
        """Print info message in blue"""
        print(f"{Fore.BLUE}ℹ {message}{Style.RESET_ALL}")
    
    def show_banner(self):
        """Display bot banner"""
        banner = f"""
{Fore.CYAN}
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║     🚀 BINANCE FUTURES TRADING BOT 🚀                       ║
║                                                              ║
║     Advanced Order Types | Risk Management | Logging        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
{Style.RESET_ALL}

{Fore.YELLOW}Environment:{Style.RESET_ALL} {'Testnet' if Config.BINANCE_TESTNET else 'Live Trading'}
{Fore.YELLOW}Default Symbol:{Style.RESET_ALL} {Config.DEFAULT_SYMBOL}
{Fore.YELLOW}Log File:{Style.RESET_ALL} {Config.LOG_FILE}
"""
        print(banner)
    
    def show_account_info(self):
        """Display account information"""
        try:
            account = self.client.get_account_info()
            balance = self.client.get_balance()
            
            print(f"\n{Fore.CYAN}💰 Account Information{Style.RESET_ALL}")
            print(f"Balance: ${balance:.2f} USDT")
            print(f"Total Wallet Balance: ${float(account.get('totalWalletBalance', 0)):.2f}")
            print(f"Available Balance: ${float(account.get('availableBalance', 0)):.2f}")
            print(f"Total Unrealized PNL: ${float(account.get('totalUnrealizedProfit', 0)):.2f}")
            
        except Exception as e:
            self.print_error(f"Failed to get account info: {str(e)}")
    
    def show_help(self):
        """Display help information"""
        help_text = f"""
{Fore.CYAN}📖 Binance Futures Trading Bot - Help{Style.RESET_ALL}

{Fore.YELLOW}BASIC ORDERS:{Style.RESET_ALL}
  Market Order:     python bot.py market BTCUSDT BUY 0.01
  Limit Order:      python bot.py limit BTCUSDT BUY 0.01 --price 50000

{Fore.YELLOW}ADVANCED ORDERS:{Style.RESET_ALL}
  OCO Order:        python bot.py oco BTCUSDT SELL 0.01 --stop-price 45000 --limit-price 55000
  TWAP Order:       python bot.py twap BTCUSDT BUY 0.1 --intervals 10 --timeframe 3600
  Grid Strategy:    python bot.py grid BTCUSDT --base-price 50000 --levels 5 --spread 2 --quantity 0.01
  Stop-Loss:        python bot.py stop BTCUSDT SELL 0.01 --percent 5

{Fore.YELLOW}MANAGEMENT:{Style.RESET_ALL}
  Account Info:     python bot.py account
  Generate Report:  python bot.py report
  List Orders:      python bot.py list [symbol]

{Fore.YELLOW}ORDER TYPES EXPLAINED:{Style.RESET_ALL}
  • Market: Execute immediately at current market price
  • Limit: Execute only at specified price or better
  • OCO: One-Cancels-Other (stop-loss + take-profit)
  • TWAP: Time-Weighted Average Price (split large orders)
  • Grid: Automated buy-low/sell-high within price range
  • Stop: Trigger order when price hits stop level

{Fore.YELLOW}RISK MANAGEMENT:{Style.RESET_ALL}
  • All inputs are validated before execution
  • Comprehensive logging of all activities
  • Balance checks before order placement
  • Price deviation warnings for limit orders

{Fore.RED}⚠ IMPORTANT:{Style.RESET_ALL}
  • Test thoroughly on testnet before live trading
  • Never risk more than you can afford to lose
  • Monitor positions actively
  • Keep API keys secure
"""
        print(help_text)
    
    def run_interactive_mode(self):
        """Run bot in interactive mode"""
        self.show_banner()
        
        while True:
            try:
                print(f"\n{Fore.CYAN}Available Commands:{Style.RESET_ALL}")
                print("1. Account Info")
                print("2. Market Order") 
                print("3. Limit Order")
                print("4. OCO Order")
                print("5. TWAP Order")
                print("6. Grid Strategy")
                print("7. Stop Order")
                print("8. List Orders")
                print("9. Generate Report")
                print("10. Help")
                print("0. Exit")
                
                choice = input(f"\n{Fore.YELLOW}Enter your choice (0-10):{Style.RESET_ALL} ").strip()
                
                if choice == '0':
                    print("Goodbye! 👋")
                    break
                elif choice == '1':
                    self.show_account_info()
                elif choice == '2':
                    self._interactive_market_order()
                elif choice == '3':
                    self._interactive_limit_order()
                elif choice == '4':
                    self._interactive_oco_order()
                elif choice == '5':
                    self._interactive_twap_order()
                elif choice == '6':
                    self._interactive_grid_strategy()
                elif choice == '7':
                    self._interactive_stop_order()
                elif choice == '8':
                    self._interactive_list_orders()
                elif choice == '9':
                    self._generate_report()
                elif choice == '10':
                    self.show_help()
                else:
                    self.print_warning("Invalid choice. Please try again.")
                    
            except KeyboardInterrupt:
                print(f"\n{Fore.YELLOW}Exiting...{Style.RESET_ALL}")
                break
            except Exception as e:
                self.print_error(f"Error: {str(e)}")
    
    def _interactive_market_order(self):
        """Interactive market order placement"""
        try:
            print(f"\n{Fore.CYAN}📊 Market Order{Style.RESET_ALL}")
            
            symbol = input(f"Symbol [{Config.DEFAULT_SYMBOL}]: ").strip().upper() or Config.DEFAULT_SYMBOL
            side = input("Side (BUY/SELL): ").strip().upper()
            quantity = float(input("Quantity: ").strip())
            
            # Show estimate
            estimate = self.managers['market'].estimate_order_cost(symbol, side, quantity)
            
            print(f"\n{Fore.YELLOW}Order Estimate:{Style.RESET_ALL}")
            print(f"Execution Price: ${estimate['execution_price']:.4f}")
            print(f"Total Cost: ${estimate['estimated_cost_with_slippage']:.2f}")
            
            confirm = input(f"\n{Fore.YELLOW}Execute order? (y/N):{Style.RESET_ALL} ").lower()
            
            if confirm == 'y':
                result = self.managers['market'].execute_market_order(symbol, side, quantity)
                self.print_success(f"Market order executed: {result['orderId']}")
            else:
                self.print_info("Order cancelled")
                
        except Exception as e:
            self.print_error(f"Failed to place market order: {str(e)}")
    
    def _interactive_limit_order(self):
        """Interactive limit order placement"""
        try:
            print(f"\n{Fore.CYAN}📋 Limit Order{Style.RESET_ALL}")
            
            symbol = input(f"Symbol [{Config.DEFAULT_SYMBOL}]: ").strip().upper() or Config.DEFAULT_SYMBOL
            side = input("Side (BUY/SELL): ").strip().upper()
            quantity = float(input("Quantity: ").strip())
            price = float(input("Limit Price: ").strip())
            
            # Show price analysis
            analysis = self.managers['limit'].get_price_analysis(symbol, price, side)
            
            print(f"\n{Fore.YELLOW}Price Analysis:{Style.RESET_ALL}")
            print(f"Current Price: ${analysis['current_price']:.4f}")
            print(f"Fill Likelihood: {analysis['fill_likelihood']}")
            print(f"Analysis: {analysis['analysis']}")
            
            confirm = input(f"\n{Fore.YELLOW}Place order? (y/N):{Style.RESET_ALL} ").lower()
            
            if confirm == 'y':
                result = self.managers['limit'].execute_limit_order(symbol, side, quantity, price)
                self.print_success(f"Limit order placed: {result['orderId']}")
            else:
                self.print_info("Order cancelled")
                
        except Exception as e:
            self.print_error(f"Failed to place limit order: {str(e)}")
    
    def _interactive_oco_order(self):
        """Interactive OCO order placement"""
        try:
            print(f"\n{Fore.CYAN}🔄 OCO Order{Style.RESET_ALL}")
            
            symbol = input(f"Symbol [{Config.DEFAULT_SYMBOL}]: ").strip().upper() or Config.DEFAULT_SYMBOL
            side = input("Side (BUY/SELL): ").strip().upper()
            quantity = float(input("Quantity: ").strip())
            stop_price = float(input("Stop Price: ").strip())
            limit_price = float(input("Limit Price: ").strip())
            
            # Show analysis
            current_price = self.client.get_current_price(symbol)
            print(f"\n{Fore.YELLOW}OCO Analysis:{Style.RESET_ALL}")
            print(f"Current Price: ${current_price:.4f}")
            print(f"Stop Price: ${stop_price:.4f} ({((stop_price - current_price) / current_price) * 100:+.2f}%)")
            print(f"Limit Price: ${limit_price:.4f} ({((limit_price - current_price) / current_price) * 100:+.2f}%)")
            
            confirm = input(f"\n{Fore.YELLOW}Place OCO order? (y/N):{Style.RESET_ALL} ").lower()
            
            if confirm == 'y':
                result = self.managers['oco'].execute_oco_order(symbol, side, quantity, stop_price, limit_price)
                self.print_success(f"OCO order created: {result['oco_id']}")
            else:
                self.print_info("Order cancelled")
                
        except Exception as e:
            self.print_error(f"Failed to place OCO order: {str(e)}")
    
    def _interactive_twap_order(self):
        """Interactive TWAP order creation"""
        try:
            print(f"\n{Fore.CYAN}⏱️ TWAP Order{Style.RESET_ALL}")
            
            symbol = input(f"Symbol [{Config.DEFAULT_SYMBOL}]: ").strip().upper() or Config.DEFAULT_SYMBOL
            side = input("Side (BUY/SELL): ").strip().upper()
            total_quantity = float(input("Total Quantity: ").strip())
            intervals = int(input("Number of Intervals: ").strip())
            timeframe = int(input("Time Frame (seconds): ").strip())
            
            # Show TWAP analysis
            quantity_per_order = total_quantity / intervals
            time_per_order = timeframe / intervals
            
            print(f"\n{Fore.YELLOW}TWAP Analysis:{Style.RESET_ALL}")
            print(f"Quantity per Order: {quantity_per_order:.6f}")
            print(f"Time between Orders: {time_per_order:.1f} seconds")
            print(f"Total Duration: {timeframe/60:.1f} minutes")
            
            confirm = input(f"\n{Fore.YELLOW}Create TWAP order? (y/N):{Style.RESET_ALL} ").lower()
            
            if confirm == 'y':
                result = self.managers['twap'].create_twap_order(symbol, side, total_quantity, intervals, timeframe)
                self.print_success(f"TWAP order created: {result['twap_id']}")
                
                start_now = input(f"{Fore.YELLOW}Start execution now? (y/N):{Style.RESET_ALL} ").lower()
                if start_now == 'y':
                    self.managers['twap'].start_twap_execution(result['twap_id'])
                    self.print_success("TWAP execution started!")
            else:
                self.print_info("Order cancelled")
                
        except Exception as e:
            self.print_error(f"Failed to create TWAP order: {str(e)}")
    
    def _interactive_grid_strategy(self):
        """Interactive grid strategy creation"""
        try:
            print(f"\n{Fore.CYAN}🔲 Grid Strategy{Style.RESET_ALL}")
            
            symbol = input(f"Symbol [{Config.DEFAULT_SYMBOL}]: ").strip().upper() or Config.DEFAULT_SYMBOL
            
            # Get current price as default base price
            current_price = self.client.get_current_price(symbol)
            base_price_input = input(f"Base Price [{current_price:.4f}]: ").strip()
            base_price = float(base_price_input) if base_price_input else current_price
            
            levels = int(input("Grid Levels: ").strip())
            spread = float(input("Spread Percentage: ").strip())
            quantity = float(input("Quantity per Level: ").strip())
            
            # Show grid analysis
            total_quantity = quantity * levels * 2  # Both buy and sell sides
            price_range_lower = base_price * (1 - (spread / 100) * levels)
            price_range_upper = base_price * (1 + (spread / 100) * levels)
            
            print(f"\n{Fore.YELLOW}Grid Analysis:{Style.RESET_ALL}")
            print(f"Price Range: ${price_range_lower:.4f} - ${price_range_upper:.4f}")
            print(f"Total Quantity: {total_quantity}")
            print(f"Estimated Capital: ~${total_quantity * base_price:.2f}")
            
            confirm = input(f"\n{Fore.YELLOW}Create grid strategy? (y/N):{Style.RESET_ALL} ").lower()
            
            if confirm == 'y':
                result = self.managers['grid'].create_grid_strategy(symbol, base_price, levels, spread, quantity)
                self.print_success(f"Grid strategy created: {result['grid_id']}")
                
                start_now = input(f"{Fore.YELLOW}Start execution now? (y/N):{Style.RESET_ALL} ").lower()
                if start_now == 'y':
                    self.managers['grid'].start_grid_execution(result['grid_id'])
                    self.print_success("Grid strategy started!")
            else:
                self.print_info("Strategy cancelled")
                
        except Exception as e:
            self.print_error(f"Failed to create grid strategy: {str(e)}")
    
    def _interactive_stop_order(self):
        """Interactive stop order placement"""
        try:
            print(f"\n{Fore.CYAN}🛑 Stop Order{Style.RESET_ALL}")
            
            symbol = input(f"Symbol [{Config.DEFAULT_SYMBOL}]: ").strip().upper() or Config.DEFAULT_SYMBOL
            side = input("Side (BUY/SELL): ").strip().upper()
            quantity = float(input("Quantity: ").strip())
            
            order_type = input("Order Type (stop-loss/take-profit/custom): ").strip().lower()
            
            if order_type == 'stop-loss':
                percent = float(input("Stop-Loss Percentage: ").strip())
                result = self.managers['stop'].create_stop_loss_order(symbol, side, quantity, percent)
                self.print_success(f"Stop-loss order placed: {result['orderId']}")
            elif order_type == 'take-profit':
                percent = float(input("Take-Profit Percentage: ").strip())
                result = self.managers['stop'].create_take_profit_order(symbol, side, quantity, percent)
                self.print_success(f"Take-profit order placed: {result['orderId']}")
            else:
                stop_price = float(input("Stop Price: ").strip())
                limit_price = float(input("Limit Price: ").strip())
                result = self.managers['stop'].execute_stop_limit_order(symbol, side, quantity, stop_price, limit_price)
                self.print_success(f"Stop-limit order placed: {result['orderId']}")
                
        except Exception as e:
            self.print_error(f"Failed to place stop order: {str(e)}")
    
    def _interactive_list_orders(self):
        """Interactive order listing"""
        try:
            symbol = input(f"Symbol [{Config.DEFAULT_SYMBOL}] (or 'all'): ").strip().upper()
            if not symbol or symbol == 'ALL':
                symbol = None
            elif symbol == Config.DEFAULT_SYMBOL:
                symbol = Config.DEFAULT_SYMBOL
            
            orders = self.client.get_open_orders(symbol)
            
            if not orders:
                self.print_info("No open orders found")
                return
            
            print(f"\n{Fore.CYAN}📋 Open Orders{Style.RESET_ALL}")
            for order in orders:
                status_color = Fore.GREEN if order['status'] == 'NEW' else Fore.YELLOW
                print(f"{status_color}• {order['symbol']} | {order['side']} {order['origQty']} @ ${order.get('price', 'Market')} | {order['type']} | {order['status']}{Style.RESET_ALL}")
                
        except Exception as e:
            self.print_error(f"Failed to list orders: {str(e)}")
    
    def _generate_report(self):
        """Generate trading report"""
        try:
            print(f"\n{Fore.CYAN}📊 Generating Trading Report...{Style.RESET_ALL}")
            
            report_files = generate_report()
            
            print(f"\n{Fore.YELLOW}Reports Generated:{Style.RESET_ALL}")
            for report_type, filepath in report_files.items():
                print(f"• {report_type.upper()}: {filepath}")
            
            self.print_success("Trading report generated successfully!")
            
        except Exception as e:
            self.print_error(f"Failed to generate report: {str(e)}")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Binance Futures Trading Bot')
    parser.add_argument('command', nargs='?', help='Command to execute')
    parser.add_argument('symbol', nargs='?', help='Trading symbol')
    parser.add_argument('side', nargs='?', help='Order side (BUY/SELL)')
    parser.add_argument('quantity', nargs='?', type=float, help='Order quantity')
    parser.add_argument('--price', type=float, help='Order price')
    parser.add_argument('--interactive', action='store_true', help='Run in interactive mode')
    
    args = parser.parse_args()
    
    try:
        bot = TradingBot()
        
        if args.interactive or not args.command:
            bot.run_interactive_mode()
        elif args.command == 'help':
            bot.show_help()
        elif args.command == 'account':
            bot.show_account_info()
        elif args.command == 'report':
            bot._generate_report()
        else:
            print(f"{Fore.YELLOW}Use --interactive for interactive mode or 'help' for command help{Style.RESET_ALL}")
            
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Bot stopped by user{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}Fatal error: {str(e)}{Style.RESET_ALL}")
        sys.exit(1)

if __name__ == "__main__":
    main()
