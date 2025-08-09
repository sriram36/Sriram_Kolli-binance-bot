"""
Stop-Limit Orders Implementation for Binance Futures Trading Bot
"""
import sys
import argparse
import time
from typing import Dict, Any, Optional
from utils.binance_client import get_binance_client
from utils.validators import validate_order, ValidationError
from utils.logger import get_logger

class StopLimitOrderManager:
    """Manager class for Stop-Limit order operations"""
    
    def __init__(self):
        self.client = get_binance_client()
        self.logger = get_logger("StopLimitOrders")
    
    def execute_stop_limit_order(self, symbol: str, side: str, quantity: float, 
                               stop_price: float, limit_price: float, 
                               time_in_force: str = "GTC") -> Dict[str, Any]:
        """
        Execute a stop-limit order
        
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            quantity: Order quantity
            stop_price: Price at which the stop order is triggered
            limit_price: Limit price for the triggered order
            time_in_force: GTC, IOC, or FOK
        """
        try:
            # Validate inputs
            order_data = validate_order(symbol, side, quantity)
            
            # Validate stop and limit prices
            stop_price = self.validate_price(stop_price)
            limit_price = self.validate_price(limit_price)
            
            # Validate time in force
            valid_tif = ['GTC', 'IOC', 'FOK']
            if time_in_force not in valid_tif:
                raise ValidationError(f"Invalid time in force: {time_in_force}. Must be one of {valid_tif}")
            
            # Get current market price for validation
            current_price = self.client.get_current_price(symbol)
            
            # Validate stop-limit logic
            self._validate_stop_limit_logic(side, current_price, stop_price, limit_price)
            
            self.logger.info(f"Placing stop-limit order: {side} {quantity} {symbol}")
            self.logger.info(f"Stop Price: ${stop_price:.4f}, Limit Price: ${limit_price:.4f}")
            
            # For Binance Futures, we use STOP_MARKET for simplicity
            # More complex stop-limit can be implemented with conditional orders
            order_result = self.client.place_stop_limit_order(
                symbol=order_data['symbol'],
                side=order_data['side'],
                quantity=order_data['quantity'],
                price=limit_price,
                stop_price=stop_price
            )
            
            self.logger.info(f"Stop-limit order placed successfully: {order_result['orderId']}")
            return order_result
            
        except ValidationError as e:
            self.logger.log_validation_error("StopLimitOrder", str(e))
            raise
        except Exception as e:
            self.logger.error(f"Failed to execute stop-limit order: {str(e)}")
            raise
    
    def validate_price(self, price: float) -> float:
        """Validate price value"""
        if price <= 0:
            raise ValidationError(f"Price must be positive: {price}")
        return price
    
    def _validate_stop_limit_logic(self, side: str, current_price: float, stop_price: float, limit_price: float):
        """Validate stop-limit order logic"""
        side = side.upper()
        
        if side == 'BUY':
            # For BUY stop-limit: stop_price should be above current price
            # This is typically used to buy on breakout
            if stop_price <= current_price:
                raise ValidationError(
                    f"For BUY stop-limit: stop price ({stop_price}) must be above current price ({current_price})"
                )
            
            # Limit price should be at or above stop price for BUY
            if limit_price < stop_price:
                self.logger.warning(
                    f"BUY stop-limit: limit price ({limit_price}) is below stop price ({stop_price}). "
                    "Order may not fill if price gaps up."
                )
        
        elif side == 'SELL':
            # For SELL stop-limit: stop_price should be below current price
            # This is typically used as stop-loss
            if stop_price >= current_price:
                raise ValidationError(
                    f"For SELL stop-limit: stop price ({stop_price}) must be below current price ({current_price})"
                )
            
            # Limit price should be at or below stop price for SELL
            if limit_price > stop_price:
                self.logger.warning(
                    f"SELL stop-limit: limit price ({limit_price}) is above stop price ({stop_price}). "
                    "Order may not fill if price gaps down."
                )
    
    def create_stop_loss_order(self, symbol: str, side: str, quantity: float, 
                             stop_loss_percent: float) -> Dict[str, Any]:
        """
        Create a stop-loss order based on percentage from current price
        
        Args:
            symbol: Trading symbol
            side: BUY (for short position) or SELL (for long position)
            quantity: Position quantity to close
            stop_loss_percent: Percentage below/above current price for stop
        """
        try:
            current_price = self.client.get_current_price(symbol)
            
            if side.upper() == 'SELL':
                # Stop-loss for long position: sell below current price
                stop_price = current_price * (1 - stop_loss_percent / 100)
                limit_price = stop_price * 0.995  # 0.5% below stop for safety
            else:
                # Stop-loss for short position: buy above current price
                stop_price = current_price * (1 + stop_loss_percent / 100)
                limit_price = stop_price * 1.005  # 0.5% above stop for safety
            
            self.logger.info(f"Creating stop-loss order: {stop_loss_percent}% from current price ${current_price:.4f}")
            
            return self.execute_stop_limit_order(symbol, side, quantity, stop_price, limit_price)
            
        except Exception as e:
            self.logger.error(f"Failed to create stop-loss order: {str(e)}")
            raise
    
    def create_take_profit_order(self, symbol: str, side: str, quantity: float, 
                               take_profit_percent: float) -> Dict[str, Any]:
        """
        Create a take-profit order based on percentage from current price
        """
        try:
            current_price = self.client.get_current_price(symbol)
            
            if side.upper() == 'SELL':
                # Take-profit for long position: sell above current price
                stop_price = current_price * (1 + take_profit_percent / 100)
                limit_price = stop_price * 0.999  # Slightly below for better fill
            else:
                # Take-profit for short position: buy below current price  
                stop_price = current_price * (1 - take_profit_percent / 100)
                limit_price = stop_price * 1.001  # Slightly above for better fill
            
            self.logger.info(f"Creating take-profit order: {take_profit_percent}% from current price ${current_price:.4f}")
            
            return self.execute_stop_limit_order(symbol, side, quantity, stop_price, limit_price)
            
        except Exception as e:
            self.logger.error(f"Failed to create take-profit order: {str(e)}")
            raise
    
    def monitor_stop_order(self, symbol: str, order_id: str, check_interval: int = 5, max_duration: int = 3600) -> Dict[str, Any]:
        """Monitor a stop order until triggered or cancelled"""
        try:
            start_time = time.time()
            
            self.logger.info(f"Monitoring stop order {order_id}")
            
            while time.time() - start_time < max_duration:
                order_status = self.client.get_order_status(symbol, order_id)
                status = order_status['status']
                
                self.logger.debug(f"Stop order {order_id} status: {status}")
                
                if status == 'FILLED':
                    self.logger.log_order_filled(
                        order_id,
                        float(order_status.get('avgPrice', 0)),
                        float(order_status['executedQty']),
                        symbol
                    )
                    return order_status
                elif status in ['CANCELED', 'REJECTED', 'EXPIRED']:
                    self.logger.info(f"Stop order {order_id} ended with status: {status}")
                    return order_status
                elif status == 'NEW':
                    # Order is still waiting to be triggered
                    current_price = self.client.get_current_price(symbol)
                    self.logger.debug(f"Stop order waiting. Current price: ${current_price:.4f}")
                
                time.sleep(check_interval)
            
            # Timeout reached
            self.logger.warning(f"Monitoring timeout reached for stop order {order_id}")
            return self.client.get_order_status(symbol, order_id)
            
        except Exception as e:
            self.logger.error(f"Error monitoring stop order {order_id}: {str(e)}")
            raise
    
    def cancel_stop_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Cancel a stop order"""
        try:
            result = self.client.cancel_order(symbol, order_id)
            self.logger.info(f"Stop order {order_id} cancelled successfully")
            return result
        except Exception as e:
            self.logger.error(f"Failed to cancel stop order {order_id}: {str(e)}")
            raise
    
    def get_stop_order_analysis(self, symbol: str, side: str, stop_price: float) -> Dict[str, Any]:
        """Analyze stop order placement"""
        try:
            current_price = self.client.get_current_price(symbol)
            order_book = self.client.get_order_book(symbol, limit=10)
            
            best_bid = float(order_book['bids'][0][0])
            best_ask = float(order_book['asks'][0][0])
            
            # Calculate distance from current price
            distance_percent = abs((stop_price - current_price) / current_price) * 100
            
            # Determine trigger likelihood
            if side.upper() == 'SELL':
                distance_to_trigger = ((current_price - stop_price) / current_price) * 100
                trigger_direction = "downward"
            else:
                distance_to_trigger = ((stop_price - current_price) / current_price) * 100
                trigger_direction = "upward"
            
            return {
                'symbol': symbol,
                'side': side,
                'stop_price': stop_price,
                'current_price': current_price,
                'best_bid': best_bid,
                'best_ask': best_ask,
                'distance_percent': distance_percent,
                'distance_to_trigger': distance_to_trigger,
                'trigger_direction': trigger_direction,
                'analysis': f"Stop will trigger on {trigger_direction} movement of {distance_to_trigger:.2f}%"
            }
            
        except Exception as e:
            self.logger.error(f"Failed to analyze stop order: {str(e)}")
            raise

def main():
    """CLI interface for stop-limit orders"""
    parser = argparse.ArgumentParser(description='Execute Binance Futures Stop-Limit Orders')
    parser.add_argument('action', choices=['place', 'stop-loss', 'take-profit', 'monitor', 'cancel', 'analyze'], help='Action to perform')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('--side', choices=['BUY', 'SELL'], help='Order side (required for place, stop-loss, take-profit)')
    parser.add_argument('--quantity', type=float, help='Order quantity (required for place, stop-loss, take-profit)')
    parser.add_argument('--stop-price', type=float, help='Stop price (required for place and analyze)')
    parser.add_argument('--limit-price', type=float, help='Limit price (required for place)')
    parser.add_argument('--percent', type=float, help='Percentage for stop-loss/take-profit (required for stop-loss, take-profit)')
    parser.add_argument('--order-id', help='Order ID (required for monitor and cancel)')
    parser.add_argument('--time-in-force', choices=['GTC', 'IOC', 'FOK'], default='GTC', help='Time in force')
    parser.add_argument('--monitor-duration', type=int, default=3600, help='Max monitoring duration in seconds')
    
    args = parser.parse_args()
    
    try:
        manager = StopLimitOrderManager()
        
        if args.action == 'place':
            if not all([args.side, args.quantity, args.stop_price, args.limit_price]):
                print("Error: --side, --quantity, --stop-price, and --limit-price are required for place action")
                sys.exit(1)
            
            # Show order analysis
            analysis = manager.get_stop_order_analysis(args.symbol, args.side, args.stop_price)
            current_price = analysis['current_price']
            
            print(f"\n=== Stop-Limit Order Analysis ===")
            print(f"Symbol: {args.symbol}")
            print(f"Current Price: ${current_price:.4f}")
            print(f"Side: {args.side}")
            print(f"Quantity: {args.quantity}")
            print(f"Stop Price: ${args.stop_price:.4f}")
            print(f"Limit Price: ${args.limit_price:.4f}")
            print(f"Analysis: {analysis['analysis']}")
            
            # Get confirmation
            confirm = input(f"\nPlace stop-limit order? (y/N): ")
            if confirm.lower() != 'y':
                print("Order cancelled.")
                return
            
            # Execute order
            result = manager.execute_stop_limit_order(
                args.symbol, args.side, args.quantity, args.stop_price, args.limit_price, args.time_in_force
            )
            
            print(f"\n=== Stop-Limit Order Placed ===")
            print(f"Order ID: {result['orderId']}")
            print(f"Status: {result['status']}")
            print(f"Symbol: {result['symbol']}")
            print(f"Side: {result['side']}")
            print(f"Quantity: {result['origQty']}")
            print(f"Stop Price: ${result.get('stopPrice', args.stop_price)}")
            
        elif args.action == 'stop-loss':
            if not all([args.side, args.quantity, args.percent]):
                print("Error: --side, --quantity, and --percent are required for stop-loss action")
                sys.exit(1)
            
            current_price = manager.client.get_current_price(args.symbol)
            print(f"\n=== Stop-Loss Order ===")
            print(f"Symbol: {args.symbol}")
            print(f"Current Price: ${current_price:.4f}")
            print(f"Side: {args.side}")
            print(f"Quantity: {args.quantity}")
            print(f"Stop-Loss: {args.percent}%")
            
            # Calculate stop price
            if args.side.upper() == 'SELL':
                stop_price = current_price * (1 - args.percent / 100)
            else:
                stop_price = current_price * (1 + args.percent / 100)
            
            print(f"Stop Price: ${stop_price:.4f}")
            
            # Get confirmation
            confirm = input(f"\nPlace stop-loss order? (y/N): ")
            if confirm.lower() != 'y':
                print("Order cancelled.")
                return
            
            # Execute order
            result = manager.create_stop_loss_order(args.symbol, args.side, args.quantity, args.percent)
            
            print(f"\n=== Stop-Loss Order Placed ===")
            print(f"Order ID: {result['orderId']}")
            print(f"Status: {result['status']}")
            
        elif args.action == 'take-profit':
            if not all([args.side, args.quantity, args.percent]):
                print("Error: --side, --quantity, and --percent are required for take-profit action")
                sys.exit(1)
            
            current_price = manager.client.get_current_price(args.symbol)
            print(f"\n=== Take-Profit Order ===")
            print(f"Symbol: {args.symbol}")
            print(f"Current Price: ${current_price:.4f}")
            print(f"Side: {args.side}")
            print(f"Quantity: {args.quantity}")
            print(f"Take-Profit: {args.percent}%")
            
            # Execute order
            result = manager.create_take_profit_order(args.symbol, args.side, args.quantity, args.percent)
            
            print(f"\n=== Take-Profit Order Placed ===")
            print(f"Order ID: {result['orderId']}")
            print(f"Status: {result['status']}")
            
        elif args.action == 'monitor':
            if not args.order_id:
                print("Error: --order-id is required for monitor action")
                sys.exit(1)
            
            print(f"Monitoring stop order {args.order_id} for up to {args.monitor_duration} seconds...")
            result = manager.monitor_stop_order(args.symbol, args.order_id, max_duration=args.monitor_duration)
            
            print(f"\n=== Final Order Status ===")
            print(f"Order ID: {result['orderId']}")
            print(f"Status: {result['status']}")
            if result['status'] == 'FILLED':
                print(f"Executed Quantity: {result['executedQty']}")
                print(f"Average Price: ${result.get('avgPrice', 'N/A')}")
            
        elif args.action == 'cancel':
            if not args.order_id:
                print("Error: --order-id is required for cancel action")
                sys.exit(1)
            
            result = manager.cancel_stop_order(args.symbol, args.order_id)
            print(f"Stop order {args.order_id} cancelled successfully")
            
        elif args.action == 'analyze':
            if not all([args.side, args.stop_price]):
                print("Error: --side and --stop-price are required for analyze action")
                sys.exit(1)
            
            analysis = manager.get_stop_order_analysis(args.symbol, args.side, args.stop_price)
            
            print(f"\n=== Stop Order Analysis ===")
            print(f"Symbol: {analysis['symbol']}")
            print(f"Side: {analysis['side']}")
            print(f"Current Price: ${analysis['current_price']:.4f}")
            print(f"Stop Price: ${analysis['stop_price']:.4f}")
            print(f"Best Bid: ${analysis['best_bid']:.4f}")
            print(f"Best Ask: ${analysis['best_ask']:.4f}")
            print(f"Distance to Trigger: {analysis['distance_to_trigger']:.2f}%")
            print(f"Analysis: {analysis['analysis']}")
    
    except ValidationError as e:
        print(f"Validation Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
