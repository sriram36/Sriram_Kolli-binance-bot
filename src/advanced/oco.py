"""
OCO (One-Cancels-the-Other) Orders Implementation for Binance Futures Trading Bot
"""
import sys
import argparse
import time
import threading
from typing import Dict, Any, Optional
from utils.binance_client import get_binance_client
from utils.validators import validate_order, ValidationError, validator
from utils.logger import get_logger

class OCOOrderManager:
    """Manager class for OCO (One-Cancels-the-Other) order operations"""
    
    def __init__(self):
        self.client = get_binance_client()
        self.logger = get_logger("OCOOrders")
        self.active_oco_orders = {}  # Track active OCO order pairs
    
    def execute_oco_order(self, symbol: str, side: str, quantity: float, stop_price: float, limit_price: float) -> Dict[str, Any]:
        """
        Execute an OCO order by placing both stop-loss and take-profit orders
        
        For SELL OCO (closing long position):
        - stop_price: Stop-loss trigger (below current price)
        - limit_price: Take-profit limit (above current price)
        
        For BUY OCO (closing short position):
        - stop_price: Stop-loss trigger (above current price)  
        - limit_price: Take-profit limit (below current price)
        """
        try:
            # Validate inputs
            order_data = validate_order(symbol, side, quantity)
            current_price = self.client.get_current_price(symbol)
            
            # Validate OCO parameters
            validated_stop, validated_limit = validator.validate_oco_parameters(
                stop_price, limit_price, current_price, side
            )
            
            self.logger.info(f"Creating OCO order: {side} {quantity} {symbol}, Stop: {validated_stop}, Limit: {validated_limit}")
            
            # Place stop-loss order (stop-market)
            stop_side = side  # Same side as main order
            stop_order = self.client.place_stop_limit_order(
                symbol=symbol,
                side=stop_side,
                quantity=quantity,
                price=validated_stop,  # For stop-market, this acts as stop price
                stop_price=validated_stop
            )
            
            # Small delay to ensure first order is processed
            time.sleep(0.1)
            
            try:
                # Place take-profit order (limit)
                limit_order = self.client.place_limit_order(
                    symbol=symbol,
                    side=side,
                    quantity=quantity,
                    price=validated_limit
                )
                
                # Create OCO tracking entry
                oco_id = f"OCO_{int(time.time())}"
                oco_data = {
                    'oco_id': oco_id,
                    'symbol': symbol,
                    'side': side,
                    'quantity': quantity,
                    'stop_order': stop_order,
                    'limit_order': limit_order,
                    'status': 'ACTIVE',
                    'created_at': time.time()
                }
                
                self.active_oco_orders[oco_id] = oco_data
                
                self.logger.info(f"OCO order created successfully: {oco_id}")
                self.logger.info(f"Stop order ID: {stop_order['orderId']}")
                self.logger.info(f"Limit order ID: {limit_order['orderId']}")
                
                return oco_data
                
            except Exception as e:
                # If limit order fails, cancel the stop order
                try:
                    self.client.cancel_order(symbol, stop_order['orderId'])
                    self.logger.error(f"Cancelled stop order {stop_order['orderId']} due to limit order failure")
                except:
                    pass
                raise Exception(f"Failed to place limit order, cancelled stop order: {str(e)}")
                
        except ValidationError as e:
            self.logger.log_validation_error("OCOOrder", str(e))
            raise
        except Exception as e:
            self.logger.error(f"Failed to execute OCO order: {str(e)}")
            raise
    
    def monitor_oco_order(self, oco_id: str, check_interval: int = 10) -> Dict[str, Any]:
        """Monitor an OCO order until one side is filled"""
        try:
            if oco_id not in self.active_oco_orders:
                raise ValueError(f"OCO order {oco_id} not found in active orders")
            
            oco_data = self.active_oco_orders[oco_id]
            symbol = oco_data['symbol']
            stop_order_id = oco_data['stop_order']['orderId']
            limit_order_id = oco_data['limit_order']['orderId']
            
            self.logger.info(f"Monitoring OCO order {oco_id}")
            
            while oco_data['status'] == 'ACTIVE':
                try:
                    # Check stop order status
                    stop_status = self.client.get_order_status(symbol, stop_order_id)
                    limit_status = self.client.get_order_status(symbol, limit_order_id)
                    
                    # Check if stop order is filled
                    if stop_status['status'] == 'FILLED':
                        self.logger.info(f"OCO {oco_id}: Stop-loss order filled at {stop_status.get('avgPrice', 'N/A')}")
                        
                        # Cancel the limit order
                        try:
                            self.client.cancel_order(symbol, limit_order_id)
                            self.logger.info(f"OCO {oco_id}: Cancelled limit order {limit_order_id}")
                        except:
                            pass  # Order might already be cancelled or filled
                        
                        oco_data['status'] = 'STOP_FILLED'
                        oco_data['filled_order'] = 'STOP'
                        oco_data['fill_price'] = float(stop_status.get('avgPrice', 0))
                        break
                    
                    # Check if limit order is filled
                    elif limit_status['status'] == 'FILLED':
                        self.logger.info(f"OCO {oco_id}: Take-profit order filled at {limit_status.get('avgPrice', 'N/A')}")
                        
                        # Cancel the stop order
                        try:
                            self.client.cancel_order(symbol, stop_order_id)
                            self.logger.info(f"OCO {oco_id}: Cancelled stop order {stop_order_id}")
                        except:
                            pass  # Order might already be cancelled
                        
                        oco_data['status'] = 'LIMIT_FILLED'
                        oco_data['filled_order'] = 'LIMIT'
                        oco_data['fill_price'] = float(limit_status.get('avgPrice', 0))
                        break
                    
                    # Check if either order is cancelled or rejected
                    elif stop_status['status'] in ['CANCELED', 'REJECTED'] or limit_status['status'] in ['CANCELED', 'REJECTED']:
                        self.logger.warning(f"OCO {oco_id}: One or both orders cancelled/rejected")
                        oco_data['status'] = 'CANCELLED'
                        break
                    
                    time.sleep(check_interval)
                    
                except Exception as e:
                    self.logger.error(f"Error checking OCO order status: {str(e)}")
                    time.sleep(check_interval)
            
            return oco_data
            
        except Exception as e:
            self.logger.error(f"Error monitoring OCO order {oco_id}: {str(e)}")
            raise
    
    def cancel_oco_order(self, oco_id: str) -> Dict[str, Any]:
        """Cancel both orders in an OCO pair"""
        try:
            if oco_id not in self.active_oco_orders:
                raise ValueError(f"OCO order {oco_id} not found")
            
            oco_data = self.active_oco_orders[oco_id]
            symbol = oco_data['symbol']
            
            results = {'cancelled_orders': []}
            
            # Cancel stop order
            try:
                stop_result = self.client.cancel_order(symbol, oco_data['stop_order']['orderId'])
                results['cancelled_orders'].append({
                    'type': 'stop',
                    'order_id': oco_data['stop_order']['orderId'],
                    'result': stop_result
                })
                self.logger.info(f"Cancelled stop order for OCO {oco_id}")
            except Exception as e:
                self.logger.warning(f"Failed to cancel stop order: {str(e)}")
            
            # Cancel limit order
            try:
                limit_result = self.client.cancel_order(symbol, oco_data['limit_order']['orderId'])
                results['cancelled_orders'].append({
                    'type': 'limit',
                    'order_id': oco_data['limit_order']['orderId'],
                    'result': limit_result
                })
                self.logger.info(f"Cancelled limit order for OCO {oco_id}")
            except Exception as e:
                self.logger.warning(f"Failed to cancel limit order: {str(e)}")
            
            # Update status
            oco_data['status'] = 'CANCELLED'
            
            return results
            
        except Exception as e:
            self.logger.error(f"Failed to cancel OCO order {oco_id}: {str(e)}")
            raise
    
    def get_active_oco_orders(self) -> Dict[str, Dict[str, Any]]:
        """Get all active OCO orders"""
        return {k: v for k, v in self.active_oco_orders.items() if v['status'] == 'ACTIVE'}
    
    def start_monitoring_thread(self, oco_id: str) -> threading.Thread:
        """Start monitoring OCO order in a separate thread"""
        def monitor():
            try:
                self.monitor_oco_order(oco_id)
            except Exception as e:
                self.logger.error(f"Error in monitoring thread for {oco_id}: {str(e)}")
        
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        return thread

def main():
    """CLI interface for OCO orders"""
    parser = argparse.ArgumentParser(description='Execute Binance Futures OCO Orders')
    parser.add_argument('action', choices=['place', 'monitor', 'cancel', 'list'], help='Action to perform')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('--side', choices=['BUY', 'SELL'], help='Order side (required for place)')
    parser.add_argument('--quantity', type=float, help='Order quantity (required for place)')
    parser.add_argument('--stop-price', type=float, help='Stop-loss price (required for place)')
    parser.add_argument('--limit-price', type=float, help='Take-profit price (required for place)')
    parser.add_argument('--oco-id', help='OCO ID (required for monitor and cancel)')
    parser.add_argument('--auto-monitor', action='store_true', help='Start monitoring automatically after placing order')
    
    args = parser.parse_args()
    
    try:
        manager = OCOOrderManager()
        
        if args.action == 'place':
            if not all([args.side, args.quantity, args.stop_price, args.limit_price]):
                print("Error: --side, --quantity, --stop-price, and --limit-price are required for place action")
                sys.exit(1)
            
            # Show order analysis
            current_price = manager.client.get_current_price(args.symbol)
            print(f"\n=== OCO Order Analysis ===")
            print(f"Symbol: {args.symbol}")
            print(f"Current Price: ${current_price:.4f}")
            print(f"Side: {args.side}")
            print(f"Quantity: {args.quantity}")
            print(f"Stop Price: ${args.stop_price:.4f} ({((args.stop_price - current_price) / current_price) * 100:+.2f}%)")
            print(f"Limit Price: ${args.limit_price:.4f} ({((args.limit_price - current_price) / current_price) * 100:+.2f}%)")
            
            # Risk/Reward calculation
            if args.side.upper() == 'SELL':
                risk = abs(args.stop_price - current_price)
                reward = abs(args.limit_price - current_price)
                print(f"Risk: ${risk:.4f}")
                print(f"Reward: ${reward:.4f}")
                print(f"Risk/Reward Ratio: 1:{reward/risk:.2f}" if risk > 0 else "Risk/Reward: N/A")
            
            # Get confirmation
            confirm = input(f"\nPlace OCO order? (y/N): ")
            if confirm.lower() != 'y':
                print("Order cancelled.")
                return
            
            # Execute OCO order
            result = manager.execute_oco_order(
                args.symbol, args.side, args.quantity, args.stop_price, args.limit_price
            )
            
            print(f"\n=== OCO Order Placed Successfully ===")
            print(f"OCO ID: {result['oco_id']}")
            print(f"Stop Order ID: {result['stop_order']['orderId']}")
            print(f"Limit Order ID: {result['limit_order']['orderId']}")
            print(f"Status: {result['status']}")
            
            if args.auto_monitor:
                print(f"\nStarting monitoring for OCO {result['oco_id']}...")
                monitor_result = manager.monitor_oco_order(result['oco_id'])
                
                print(f"\n=== OCO Order Completed ===")
                print(f"Final Status: {monitor_result['status']}")
                if 'filled_order' in monitor_result:
                    print(f"Filled Order: {monitor_result['filled_order']}")
                    print(f"Fill Price: ${monitor_result['fill_price']:.4f}")
        
        elif args.action == 'monitor':
            if not args.oco_id:
                print("Error: --oco-id is required for monitor action")
                sys.exit(1)
            
            print(f"Monitoring OCO order {args.oco_id}...")
            result = manager.monitor_oco_order(args.oco_id)
            
            print(f"\n=== OCO Order Final Status ===")
            print(f"OCO ID: {result['oco_id']}")
            print(f"Status: {result['status']}")
            if 'filled_order' in result:
                print(f"Filled Order: {result['filled_order']}")
                print(f"Fill Price: ${result['fill_price']:.4f}")
        
        elif args.action == 'cancel':
            if not args.oco_id:
                print("Error: --oco-id is required for cancel action")
                sys.exit(1)
            
            result = manager.cancel_oco_order(args.oco_id)
            print(f"OCO order {args.oco_id} cancellation completed")
            
            for cancelled in result['cancelled_orders']:
                print(f"Cancelled {cancelled['type']} order: {cancelled['order_id']}")
        
        elif args.action == 'list':
            active_orders = manager.get_active_oco_orders()
            
            if not active_orders:
                print("No active OCO orders found")
                return
            
            print(f"\n=== Active OCO Orders ===")
            for oco_id, oco_data in active_orders.items():
                print(f"\nOCO ID: {oco_id}")
                print(f"Symbol: {oco_data['symbol']}")
                print(f"Side: {oco_data['side']}")
                print(f"Quantity: {oco_data['quantity']}")
                print(f"Stop Order ID: {oco_data['stop_order']['orderId']}")
                print(f"Limit Order ID: {oco_data['limit_order']['orderId']}")
                print(f"Status: {oco_data['status']}")
                print(f"Created: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(oco_data['created_at']))}")
    
    except ValidationError as e:
        print(f"Validation Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
