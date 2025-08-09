"""
Grid Trading Strategy Implementation for Binance Futures Trading Bot
"""
import sys
import argparse
import time
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime
from utils.binance_client import get_binance_client
from utils.validators import validate_order, ValidationError, validator
from utils.logger import get_logger

class GridOrderManager:
    """Manager class for Grid Trading operations"""
    
    def __init__(self):
        self.client = get_binance_client()
        self.logger = get_logger("GridOrders")
        self.active_grids = {}  # Track active grid strategies
        self.monitoring_threads = {}  # Track monitoring threads
    
    def create_grid_strategy(self, symbol: str, base_price: float, grid_levels: int, 
                           spread_percent: float, quantity_per_level: float, 
                           side: str = "BOTH") -> Dict[str, Any]:
        """
        Create a grid trading strategy
        
        Args:
            symbol: Trading symbol
            base_price: Center price for the grid
            grid_levels: Number of grid levels on each side
            spread_percent: Percentage spread between levels
            quantity_per_level: Quantity for each grid level
            side: BOTH (buy below, sell above), BUY_ONLY, or SELL_ONLY
        """
        try:
            # Validate inputs
            grid_levels, spread_percent, base_price = validator.validate_grid_parameters(
                grid_levels, spread_percent, base_price
            )
            
            quantity_per_level = validator.validate_quantity(quantity_per_level)
            
            if side not in ["BOTH", "BUY_ONLY", "SELL_ONLY"]:
                raise ValidationError(f"Invalid side: {side}. Must be BOTH, BUY_ONLY, or SELL_ONLY")
            
            self.logger.info(f"Creating grid strategy for {symbol}: {grid_levels} levels, {spread_percent}% spread")
            
            # Calculate grid levels
            buy_levels = []
            sell_levels = []
            
            spread_multiplier = spread_percent / 100
            
            # Calculate buy levels (below base price)
            if side in ["BOTH", "BUY_ONLY"]:
                for i in range(1, grid_levels + 1):
                    price = base_price * (1 - spread_multiplier * i)
                    buy_levels.append({
                        'level': i,
                        'price': price,
                        'quantity': quantity_per_level,
                        'side': 'BUY',
                        'status': 'PENDING'
                    })
            
            # Calculate sell levels (above base price)
            if side in ["BOTH", "SELL_ONLY"]:
                for i in range(1, grid_levels + 1):
                    price = base_price * (1 + spread_multiplier * i)
                    sell_levels.append({
                        'level': i,
                        'price': price,
                        'quantity': quantity_per_level,
                        'side': 'SELL',
                        'status': 'PENDING'
                    })
            
            # Create grid tracking entry
            grid_id = f"GRID_{int(time.time())}"
            grid_data = {
                'grid_id': grid_id,
                'symbol': symbol,
                'base_price': base_price,
                'grid_levels': grid_levels,
                'spread_percent': spread_percent,
                'quantity_per_level': quantity_per_level,
                'side_mode': side,
                'buy_levels': buy_levels,
                'sell_levels': sell_levels,
                'active_orders': {},  # order_id -> level_info
                'filled_orders': [],
                'total_profit': 0.0,
                'status': 'CREATED',
                'created_at': time.time(),
                'started_at': None,
                'statistics': {
                    'orders_placed': 0,
                    'orders_filled': 0,
                    'buy_fills': 0,
                    'sell_fills': 0,
                    'total_volume': 0.0
                }
            }
            
            self.active_grids[grid_id] = grid_data
            self.logger.info(f"Grid strategy created: {grid_id}")
            
            return grid_data
            
        except ValidationError as e:
            self.logger.log_validation_error("GridStrategy", str(e))
            raise
        except Exception as e:
            self.logger.error(f"Failed to create grid strategy: {str(e)}")
            raise
    
    def start_grid_execution(self, grid_id: str) -> threading.Thread:
        """Start executing a grid strategy"""
        try:
            if grid_id not in self.active_grids:
                raise ValueError(f"Grid strategy {grid_id} not found")
            
            grid_data = self.active_grids[grid_id]
            
            if grid_data['status'] != 'CREATED':
                raise ValueError(f"Grid strategy {grid_id} is not in CREATED status")
            
            # Update status
            grid_data['status'] = 'RUNNING'
            grid_data['started_at'] = time.time()
            
            # Place initial grid orders
            self._place_initial_grid_orders(grid_id)
            
            # Start monitoring thread
            def monitor_grid():
                self._monitor_grid_execution(grid_id)
            
            thread = threading.Thread(target=monitor_grid, daemon=True)
            self.monitoring_threads[grid_id] = thread
            thread.start()
            
            self.logger.info(f"Started grid execution: {grid_id}")
            return thread
            
        except Exception as e:
            self.logger.error(f"Failed to start grid execution: {str(e)}")
            raise
    
    def _place_initial_grid_orders(self, grid_id: str):
        """Place all initial grid orders"""
        try:
            grid_data = self.active_grids[grid_id]
            symbol = grid_data['symbol']
            
            # Place buy orders
            for level in grid_data['buy_levels']:
                try:
                    order_result = self.client.place_limit_order(
                        symbol=symbol,
                        side='BUY',
                        quantity=level['quantity'],
                        price=level['price']
                    )
                    
                    # Track the order
                    order_id = order_result['orderId']
                    grid_data['active_orders'][order_id] = {
                        'level_info': level,
                        'order_result': order_result,
                        'placed_at': time.time()
                    }
                    
                    level['status'] = 'PLACED'
                    level['order_id'] = order_id
                    grid_data['statistics']['orders_placed'] += 1
                    
                    self.logger.debug(f"Grid {grid_id}: Placed BUY order {order_id} at ${level['price']:.4f}")
                    
                except Exception as e:
                    self.logger.error(f"Failed to place buy order at level {level['level']}: {str(e)}")
                    level['status'] = 'ERROR'
            
            # Place sell orders
            for level in grid_data['sell_levels']:
                try:
                    order_result = self.client.place_limit_order(
                        symbol=symbol,
                        side='SELL',
                        quantity=level['quantity'],
                        price=level['price']
                    )
                    
                    # Track the order
                    order_id = order_result['orderId']
                    grid_data['active_orders'][order_id] = {
                        'level_info': level,
                        'order_result': order_result,
                        'placed_at': time.time()
                    }
                    
                    level['status'] = 'PLACED'
                    level['order_id'] = order_id
                    grid_data['statistics']['orders_placed'] += 1
                    
                    self.logger.debug(f"Grid {grid_id}: Placed SELL order {order_id} at ${level['price']:.4f}")
                    
                except Exception as e:
                    self.logger.error(f"Failed to place sell order at level {level['level']}: {str(e)}")
                    level['status'] = 'ERROR'
            
            self.logger.info(f"Grid {grid_id}: Placed {grid_data['statistics']['orders_placed']} initial orders")
            
        except Exception as e:
            self.logger.error(f"Failed to place initial grid orders: {str(e)}")
            raise
    
    def _monitor_grid_execution(self, grid_id: str):
        """Monitor grid execution and replace filled orders"""
        try:
            grid_data = self.active_grids[grid_id]
            symbol = grid_data['symbol']
            
            self.logger.info(f"Starting grid monitoring for {grid_id}")
            
            while grid_data['status'] == 'RUNNING':
                try:
                    # Check active orders for fills
                    filled_orders = []
                    
                    for order_id, order_info in grid_data['active_orders'].items():
                        try:
                            order_status = self.client.get_order_status(symbol, order_id)
                            
                            if order_status['status'] == 'FILLED':
                                filled_orders.append((order_id, order_info, order_status))
                            elif order_status['status'] in ['CANCELED', 'REJECTED', 'EXPIRED']:
                                # Remove from active orders
                                order_info['level_info']['status'] = 'ERROR'
                                filled_orders.append((order_id, order_info, order_status))
                        
                        except Exception as e:
                            self.logger.error(f"Error checking order status {order_id}: {str(e)}")
                    
                    # Process filled orders
                    for order_id, order_info, order_status in filled_orders:
                        self._process_filled_order(grid_id, order_id, order_info, order_status)
                        
                        # Remove from active orders
                        del grid_data['active_orders'][order_id]
                    
                    # Sleep before next check
                    time.sleep(10)  # Check every 10 seconds
                    
                except Exception as e:
                    self.logger.error(f"Error in grid monitoring loop: {str(e)}")
                    time.sleep(10)
            
            self.logger.info(f"Grid monitoring stopped for {grid_id}")
            
        except Exception as e:
            self.logger.error(f"Critical error in grid monitoring: {str(e)}")
            grid_data['status'] = 'ERROR'
    
    def _process_filled_order(self, grid_id: str, order_id: str, order_info: Dict, order_status: Dict):
        """Process a filled grid order and place replacement if needed"""
        try:
            grid_data = self.active_grids[grid_id]
            symbol = grid_data['symbol']
            level_info = order_info['level_info']
            
            if order_status['status'] == 'FILLED':
                fill_price = float(order_status.get('avgPrice', level_info['price']))
                fill_qty = float(order_status['executedQty'])
                
                # Update statistics
                grid_data['statistics']['orders_filled'] += 1
                grid_data['statistics']['total_volume'] += fill_qty
                
                if level_info['side'] == 'BUY':
                    grid_data['statistics']['buy_fills'] += 1
                else:
                    grid_data['statistics']['sell_fills'] += 1
                
                # Add to filled orders
                grid_data['filled_orders'].append({
                    'order_id': order_id,
                    'side': level_info['side'],
                    'price': fill_price,
                    'quantity': fill_qty,
                    'level': level_info['level'],
                    'filled_at': time.time()
                })
                
                self.logger.info(f"Grid {grid_id}: {level_info['side']} order filled at ${fill_price:.4f}")
                
                # Calculate profit if we have matching buy/sell pairs
                self._calculate_grid_profit(grid_id)
                
                # Place replacement order on the opposite side
                self._place_replacement_order(grid_id, level_info, fill_price)
            
            # Mark level as completed
            level_info['status'] = 'FILLED' if order_status['status'] == 'FILLED' else 'ERROR'
            
        except Exception as e:
            self.logger.error(f"Error processing filled order {order_id}: {str(e)}")
    
    def _place_replacement_order(self, grid_id: str, filled_level: Dict, fill_price: float):
        """Place replacement order after a fill"""
        try:
            grid_data = self.active_grids[grid_id]
            symbol = grid_data['symbol']
            
            # For grid trading, we typically place the opposite order
            # If a buy order filled, place a sell order above
            # If a sell order filled, place a buy order below
            
            spread_multiplier = grid_data['spread_percent'] / 100
            
            if filled_level['side'] == 'BUY':
                # Place sell order above the fill price
                new_price = fill_price * (1 + spread_multiplier)
                new_side = 'SELL'
            else:
                # Place buy order below the fill price
                new_price = fill_price * (1 - spread_multiplier)
                new_side = 'BUY'
            
            try:
                order_result = self.client.place_limit_order(
                    symbol=symbol,
                    side=new_side,
                    quantity=filled_level['quantity'],
                    price=new_price
                )
                
                # Create new level info
                new_level = {
                    'level': filled_level['level'],
                    'price': new_price,
                    'quantity': filled_level['quantity'],
                    'side': new_side,
                    'status': 'PLACED',
                    'order_id': order_result['orderId'],
                    'parent_fill': fill_price
                }
                
                # Add to active orders
                order_id = order_result['orderId']
                grid_data['active_orders'][order_id] = {
                    'level_info': new_level,
                    'order_result': order_result,
                    'placed_at': time.time()
                }
                
                grid_data['statistics']['orders_placed'] += 1
                
                self.logger.info(f"Grid {grid_id}: Placed replacement {new_side} order {order_id} at ${new_price:.4f}")
                
            except Exception as e:
                self.logger.error(f"Failed to place replacement order: {str(e)}")
                
        except Exception as e:
            self.logger.error(f"Error placing replacement order: {str(e)}")
    
    def _calculate_grid_profit(self, grid_id: str):
        """Calculate realized profit from grid trading"""
        try:
            grid_data = self.active_grids[grid_id]
            
            # Simple profit calculation based on buy low, sell high principle
            buy_orders = [o for o in grid_data['filled_orders'] if o['side'] == 'BUY']
            sell_orders = [o for o in grid_data['filled_orders'] if o['side'] == 'SELL']
            
            # Match buy and sell orders for profit calculation
            total_profit = 0.0
            
            for sell_order in sell_orders:
                for buy_order in buy_orders:
                    if buy_order['price'] < sell_order['price']:
                        # Calculate profit per unit
                        profit_per_unit = sell_order['price'] - buy_order['price']
                        quantity = min(sell_order['quantity'], buy_order['quantity'])
                        profit = profit_per_unit * quantity
                        total_profit += profit
                        break
            
            grid_data['total_profit'] = total_profit
            
        except Exception as e:
            self.logger.error(f"Error calculating grid profit: {str(e)}")
    
    def stop_grid_strategy(self, grid_id: str) -> Dict[str, Any]:
        """Stop a grid strategy and cancel all open orders"""
        try:
            if grid_id not in self.active_grids:
                raise ValueError(f"Grid strategy {grid_id} not found")
            
            grid_data = self.active_grids[grid_id]
            symbol = grid_data['symbol']
            
            # Update status
            grid_data['status'] = 'STOPPING'
            
            # Cancel all active orders
            cancelled_orders = []
            for order_id in list(grid_data['active_orders'].keys()):
                try:
                    self.client.cancel_order(symbol, order_id)
                    cancelled_orders.append(order_id)
                    del grid_data['active_orders'][order_id]
                except Exception as e:
                    self.logger.error(f"Failed to cancel order {order_id}: {str(e)}")
            
            grid_data['status'] = 'STOPPED'
            self.logger.info(f"Grid strategy {grid_id} stopped. Cancelled {len(cancelled_orders)} orders.")
            
            return {
                'grid_id': grid_id,
                'cancelled_orders': cancelled_orders,
                'final_profit': grid_data['total_profit'],
                'statistics': grid_data['statistics']
            }
            
        except Exception as e:
            self.logger.error(f"Failed to stop grid strategy {grid_id}: {str(e)}")
            raise
    
    def get_grid_status(self, grid_id: str) -> Dict[str, Any]:
        """Get status of a grid strategy"""
        if grid_id not in self.active_grids:
            raise ValueError(f"Grid strategy {grid_id} not found")
        
        grid_data = self.active_grids[grid_id]
        
        # Calculate running time
        current_time = time.time()
        if grid_data['started_at']:
            running_time = current_time - grid_data['started_at']
        else:
            running_time = 0
        
        return {
            'grid_id': grid_id,
            'symbol': grid_data['symbol'],
            'status': grid_data['status'],
            'base_price': grid_data['base_price'],
            'grid_levels': grid_data['grid_levels'],
            'spread_percent': grid_data['spread_percent'],
            'active_orders_count': len(grid_data['active_orders']),
            'filled_orders_count': len(grid_data['filled_orders']),
            'total_profit': grid_data['total_profit'],
            'statistics': grid_data['statistics'],
            'running_time': running_time,
            'created_at': grid_data['created_at']
        }

def main():
    """CLI interface for Grid Trading"""
    parser = argparse.ArgumentParser(description='Execute Binance Futures Grid Trading Strategy')
    parser.add_argument('action', choices=['create', 'start', 'stop', 'status', 'list'], help='Action to perform')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('--base-price', type=float, help='Base price for grid (required for create)')
    parser.add_argument('--levels', type=int, help='Grid levels (required for create)')
    parser.add_argument('--spread', type=float, help='Spread percentage (required for create)')
    parser.add_argument('--quantity', type=float, help='Quantity per level (required for create)')
    parser.add_argument('--side', choices=['BOTH', 'BUY_ONLY', 'SELL_ONLY'], default='BOTH', help='Grid side mode')
    parser.add_argument('--grid-id', help='Grid ID (required for start, stop, status)')
    parser.add_argument('--auto-start', action='store_true', help='Start execution immediately after creation')
    
    args = parser.parse_args()
    
    try:
        manager = GridOrderManager()
        
        if args.action == 'create':
            if not all([args.base_price, args.levels, args.spread, args.quantity]):
                print("Error: --base-price, --levels, --spread, and --quantity are required for create action")
                sys.exit(1)
            
            # Show grid analysis
            total_quantity = args.quantity * args.levels * (2 if args.side == 'BOTH' else 1)
            price_range_lower = args.base_price * (1 - (args.spread / 100) * args.levels)
            price_range_upper = args.base_price * (1 + (args.spread / 100) * args.levels)
            
            print(f"\n=== Grid Strategy Analysis ===")
            print(f"Symbol: {args.symbol}")
            print(f"Base Price: ${args.base_price:.4f}")
            print(f"Grid Levels: {args.levels}")
            print(f"Spread: {args.spread}%")
            print(f"Quantity per Level: {args.quantity}")
            print(f"Side Mode: {args.side}")
            print(f"Price Range: ${price_range_lower:.4f} - ${price_range_upper:.4f}")
            print(f"Total Quantity Required: {total_quantity}")
            print(f"Total Capital Required: ~${total_quantity * args.base_price:.2f}")
            
            # Get confirmation
            confirm = input(f"\nCreate grid strategy? (y/N): ")
            if confirm.lower() != 'y':
                print("Strategy cancelled.")
                return
            
            # Create grid strategy
            result = manager.create_grid_strategy(
                args.symbol, args.base_price, args.levels, args.spread, args.quantity, args.side
            )
            
            print(f"\n=== Grid Strategy Created ===")
            print(f"Grid ID: {result['grid_id']}")
            print(f"Status: {result['status']}")
            print(f"Buy Levels: {len(result['buy_levels'])}")
            print(f"Sell Levels: {len(result['sell_levels'])}")
            
            if args.auto_start:
                print(f"\nStarting grid execution...")
                manager.start_grid_execution(result['grid_id'])
                print(f"Grid strategy started!")
        
        elif args.action == 'start':
            if not args.grid_id:
                print("Error: --grid-id is required for start action")
                sys.exit(1)
            
            print(f"Starting grid strategy: {args.grid_id}")
            manager.start_grid_execution(args.grid_id)
            print(f"Grid strategy started!")
        
        elif args.action == 'stop':
            if not args.grid_id:
                print("Error: --grid-id is required for stop action")
                sys.exit(1)
            
            result = manager.stop_grid_strategy(args.grid_id)
            
            print(f"\n=== Grid Strategy Stopped ===")
            print(f"Grid ID: {result['grid_id']}")
            print(f"Cancelled Orders: {len(result['cancelled_orders'])}")
            print(f"Final Profit: ${result['final_profit']:.4f}")
            print(f"Orders Placed: {result['statistics']['orders_placed']}")
            print(f"Orders Filled: {result['statistics']['orders_filled']}")
        
        elif args.action == 'status':
            if not args.grid_id:
                print("Error: --grid-id is required for status action")
                sys.exit(1)
            
            status = manager.get_grid_status(args.grid_id)
            
            print(f"\n=== Grid Strategy Status ===")
            print(f"Grid ID: {status['grid_id']}")
            print(f"Symbol: {status['symbol']}")
            print(f"Status: {status['status']}")
            print(f"Base Price: ${status['base_price']:.4f}")
            print(f"Grid Levels: {status['grid_levels']}")
            print(f"Spread: {status['spread_percent']}%")
            print(f"Active Orders: {status['active_orders_count']}")
            print(f"Filled Orders: {status['filled_orders_count']}")
            print(f"Total Profit: ${status['total_profit']:.4f}")
            print(f"Running Time: {status['running_time']:.0f} seconds")
            
            stats = status['statistics']
            print(f"\n=== Statistics ===")
            print(f"Orders Placed: {stats['orders_placed']}")
            print(f"Orders Filled: {stats['orders_filled']}")
            print(f"Buy Fills: {stats['buy_fills']}")
            print(f"Sell Fills: {stats['sell_fills']}")
            print(f"Total Volume: {stats['total_volume']}")
        
        elif args.action == 'list':
            active_grids = {k: v for k, v in manager.active_grids.items()}
            
            if not active_grids:
                print("No grid strategies found")
                return
            
            print(f"\n=== Grid Strategies ===")
            for grid_id, grid_data in active_grids.items():
                status = manager.get_grid_status(grid_id)
                print(f"\nGrid ID: {grid_id}")
                print(f"Symbol: {grid_data['symbol']}")
                print(f"Status: {status['status']}")
                print(f"Base Price: ${status['base_price']:.4f}")
                print(f"Active Orders: {status['active_orders_count']}")
                print(f"Profit: ${status['total_profit']:.4f}")
                print(f"Created: {datetime.fromtimestamp(grid_data['created_at']).strftime('%Y-%m-%d %H:%M:%S')}")
    
    except ValidationError as e:
        print(f"Validation Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
