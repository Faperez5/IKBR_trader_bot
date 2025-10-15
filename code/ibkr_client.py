"""
ibkr_client.py - IBKR API Connection Handler

Manages connection to Interactive Brokers TWS/Gateway with async support.
Handles connection lifecycle, error recovery, and reconnection logic.
"""

import asyncio
from typing import Optional, List
import logging
from datetime import datetime

from ib_async import IB, util
from ib_async.contract import Stock

from config import IBKR_CONFIG, DATA_CONFIG

logger = logging.getLogger(__name__)


class IBKRClient:
    """
    Asynchronous IBKR client wrapper with connection management.
    
    This class provides a robust interface to the IBKR API with:
    - Automatic connection management
    - Error handling and retry logic
    - Async/await support
    - Connection state monitoring
    """
    
    def __init__(
        self,
        host: str = IBKR_CONFIG['host'],
        port: int = IBKR_CONFIG['port'],
        client_id: int = IBKR_CONFIG['client_id'],
        timeout: int = IBKR_CONFIG['timeout']
    ):
        """
        Initialize IBKR client
        
        Args:
            host: TWS/Gateway host address
            port: Connection port
            client_id: Unique client identifier
            timeout: Connection timeout in seconds
        """
        self.host = host
        self.port = port
        self.client_id = client_id
        self.timeout = timeout
        
        self.ib: Optional[IB] = None
        self.connected: bool = False
        self._connection_lock = asyncio.Lock()
        
        logger.info(f"Initialized IBKRClient (host={host}, port={port}, client_id={client_id})")
    
    async def connect(self) -> bool:
        """
        Establish connection to IBKR TWS/Gateway
        
        Returns:
            True if connection successful, False otherwise
        """
        async with self._connection_lock:
            if self.connected and self.ib and self.ib.isConnected():
                logger.info("Already connected to IBKR")
                return True
            
            try:
                self.ib = IB()
                logger.info(f"Connecting to IBKR at {self.host}:{self.port}...")
                
                await self.ib.connectAsync(
                    host=self.host,
                    port=self.port,
                    clientId=self.client_id,
                    timeout=self.timeout
                )
                
                self.connected = True
                logger.info("Successfully connected to IBKR")
                
                # Log connection details
                logger.info(f"Account: {self.ib.managedAccounts()}")
                
                return True
                
            except Exception as e:
                self.connected = False
                logger.error(f"Failed to connect to IBKR: {e}")
                return False
    
    async def disconnect(self):
        """Disconnect from IBKR"""
        async with self._connection_lock:
            if self.ib and self.ib.isConnected():
                self.ib.disconnect()
                self.connected = False
                logger.info("Disconnected from IBKR")
            else:
                logger.warning("Not connected to IBKR")
    
    async def ensure_connected(self) -> bool:
        """
        Ensure connection is active, reconnect if necessary
        
        Returns:
            True if connected, False otherwise
        """
        if self.connected and self.ib and self.ib.isConnected():
            return True
        
        logger.warning("Connection lost, attempting to reconnect...")
        return await self.connect()
    
    async def get_historical_data(
        self,
        symbol: str,
        exchange: str = 'SMART',
        currency: str = 'USD',
        duration: str = DATA_CONFIG['duration'],
        bar_size: str = DATA_CONFIG['bar_size'],
        what_to_show: str = DATA_CONFIG['what_to_show'],
        use_rth: bool = DATA_CONFIG['use_rth'],
        end_datetime: str = '',
    ) -> Optional[List]:
        """
        Request historical data for a stock
        
        Args:
            symbol: Stock ticker symbol
            exchange: Exchange (default: SMART routing)
            currency: Currency (default: USD)
            duration: Data duration (e.g., '1 D', '1 W', '1 M')
            bar_size: Bar size (e.g., '1 min', '5 mins', '1 hour')
            what_to_show: Data type ('TRADES', 'MIDPOINT', 'BID', 'ASK')
            use_rth: Use Regular Trading Hours only
            end_datetime: End date/time (empty string for current time)
        
        Returns:
            List of bar data or None if failed
        """
        if not await self.ensure_connected():
            logger.error("Cannot retrieve data: not connected to IBKR")
            return None
        
        try:
            # Create contract
            contract = Stock(symbol, exchange, currency)
            
            logger.info(f"Requesting historical data for {symbol}...")
            
            # Request data
            bars = await self.ib.reqHistoricalDataAsync(
                contract=contract,
                endDateTime=end_datetime,
                durationStr=duration,
                barSizeSetting=bar_size,
                whatToShow=what_to_show,
                useRTH=use_rth,
                formatDate=DATA_CONFIG['format_date']
            )
            
            if bars:
                logger.info(f"Retrieved {len(bars)} bars for {symbol}")
                return bars
            else:
                logger.warning(f"No data retrieved for {symbol}")
                return None
                
        except Exception as e:
            logger.error(f"Error retrieving data for {symbol}: {e}")
            return None
    
    async def get_multiple_stocks_data(
        self,
        symbols: List[str],
        **kwargs
    ) -> dict:
        """
        Request historical data for multiple stocks concurrently
        
        Args:
            symbols: List of stock ticker symbols
            **kwargs: Additional arguments passed to get_historical_data
        
        Returns:
            Dictionary mapping symbols to their data
        """
        if not await self.ensure_connected():
            logger.error("Cannot retrieve data: not connected to IBKR")
            return {}
        
        logger.info(f"Requesting data for {len(symbols)} stocks...")
        
        # Create tasks for concurrent execution
        tasks = []
        for symbol in symbols:
            task = self.get_historical_data(symbol, **kwargs)
            tasks.append(task)
            
            # Add small delay to avoid overwhelming the API
            await asyncio.sleep(DATA_CONFIG['request_delay'])
        
        # Execute all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        data_dict = {}
        for symbol, result in zip(symbols, results):
            if isinstance(result, Exception):
                logger.error(f"Error for {symbol}: {result}")
                data_dict[symbol] = None
            else:
                data_dict[symbol] = result
        
        successful = sum(1 for v in data_dict.values() if v is not None)
        logger.info(f"Successfully retrieved data for {successful}/{len(symbols)} stocks")
        
        return data_dict
    
    async def get_contract_details(self, symbol: str, exchange: str = 'SMART', currency: str = 'USD'):
        """
        Get contract details for a stock
        
        Args:
            symbol: Stock ticker symbol
            exchange: Exchange
            currency: Currency
        
        Returns:
            Contract details or None
        """
        if not await self.ensure_connected():
            return None
        
        try:
            contract = Stock(symbol, exchange, currency)
            details = await self.ib.reqContractDetailsAsync(contract)
            
            if details:
                logger.info(f"Retrieved contract details for {symbol}")
                return details[0]
            else:
                logger.warning(f"No contract details found for {symbol}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting contract details for {symbol}: {e}")
            return None
    
    def is_connected(self) -> bool:
        """Check if connected to IBKR"""
        return self.connected and self.ib and self.ib.isConnected()
    
    def get_managed_accounts(self) -> List[str]:
        """Get list of managed accounts"""
        if self.is_connected():
            return self.ib.managedAccounts()
        return []
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.disconnect()


# Utility function for easy client creation
async def create_client() -> IBKRClient:
    """
    Create and connect an IBKR client
    
    Returns:
        Connected IBKRClient instance
    """
    client = IBKRClient()
    await client.connect()
    return client

