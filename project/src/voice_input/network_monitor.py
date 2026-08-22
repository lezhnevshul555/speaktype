# src/voice_input/network_monitor.py
# Network connectivity monitoring for SpeakType system

import threading
import time
import logging
import socket
from typing import Callable, Optional

class NetworkMonitor:
    """Monitor network connectivity and notify status changes."""
    
    def __init__(self, status_callback: Optional[Callable[[bool], None]] = None):
        """
        Initialize network monitor.
        
        Args:
            status_callback: Function called when network status changes (online: bool)
        """
        self.status_callback = status_callback
        self.is_online = True  # Assume online initially
        self._running = False
        self._monitor_thread = None
        self._lock = threading.Lock()
        
        # Check intervals (seconds)
        self.online_check_interval = 5    # Check every 5s when online
        self.offline_check_interval = 2   # Check every 2s when offline
        
        # Test hosts (Google DNS and primary domain)
        self.test_hosts = [
            ("8.8.8.8", 53),        # Google DNS
            ("google.com", 80),     # Google HTTP
        ]
    
    def _single_connectivity_check(self) -> bool:
        """
        Perform single connectivity check by testing multiple hosts.
        
        Returns:
            bool: True if any host is reachable
        """
        for host, port in self.test_hosts:
            try:
                # Create socket with 1 second timeout
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1.0)
                result = sock.connect_ex((host, port))
                sock.close()
                
                if result == 0:
                    return True
                    
            except Exception as e:
                logging.debug(f"Network check failed for {host}:{port} - {e}")
                continue
        
        return False
    
    def _check_connectivity(self) -> bool:
        """
        Check network connectivity with 3 retry attempts to reduce false positives.
        
        Returns:
            bool: True if network is available after retry attempts
        """
        retries = 3
        for attempt in range(retries):
            if self._single_connectivity_check():
                if attempt > 0:
                    logging.debug(f"Network check succeeded on attempt {attempt + 1}")
                return True
            
            # Don't sleep after the last attempt
            if attempt < retries - 1:
                logging.debug(f"Network check attempt {attempt + 1} failed, retrying in 0.5s...")
                time.sleep(0.5)
        
        logging.debug(f"Network check failed after {retries} attempts")
        return False
    
    def _monitor_loop(self):
        """Main monitoring loop running in background thread."""
        logging.info("Network monitor started")
        
        while self._running:
            try:
                # Check current connectivity
                current_status = self._check_connectivity()
                
                # Check if status changed
                with self._lock:
                    if current_status != self.is_online:
                        old_status = self.is_online
                        self.is_online = current_status
                        
                        # Log status change
                        status_text = "online" if current_status else "offline"
                        logging.info(f"Network status changed: {status_text}")
                        
                        # Notify callback if provided
                        if self.status_callback:
                            try:
                                self.status_callback(current_status)
                            except Exception as e:
                                logging.error(f"Error in network status callback: {e}")
                
                # Determine sleep interval based on current status
                sleep_interval = (self.online_check_interval if current_status 
                                else self.offline_check_interval)
                
                # Sleep with frequent checks to allow quick shutdown
                for _ in range(int(sleep_interval * 10)):  # Check every 0.1s
                    if not self._running:
                        break
                    time.sleep(0.1)
                    
            except Exception as e:
                logging.error(f"Error in network monitor loop: {e}")
                time.sleep(1.0)  # Brief pause on error
        
        logging.info("Network monitor stopped")
    
    def start(self):
        """Start network monitoring."""
        with self._lock:
            if self._running:
                logging.warning("Network monitor already running")
                return
            
            self._running = True
            self._monitor_thread = threading.Thread(target=self._monitor_loop, name="NetworkMonitor")
            self._monitor_thread.daemon = True
            self._monitor_thread.start()
            
            logging.info("Network monitor thread started")
    
    def stop(self):
        """Stop network monitoring."""
        with self._lock:
            if not self._running:
                return
            
            self._running = False
        
        # Wait for thread to finish
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2.0)
            if self._monitor_thread.is_alive():
                logging.warning("Network monitor thread did not terminate cleanly")
        
        logging.info("Network monitor stopped")
    
    def get_status(self) -> bool:
        """
        Get current network status.
        
        Returns:
            bool: True if network is available
        """
        with self._lock:
            return self.is_online
    
    def force_check(self) -> bool:
        """
        Force immediate network check and return result.
        
        Returns:
            bool: Current network status
        """
        current_status = self._check_connectivity()
        
        with self._lock:
            if current_status != self.is_online:
                self.is_online = current_status
                logging.info(f"Forced network check: {'online' if current_status else 'offline'}")
                
                # Notify callback
                if self.status_callback:
                    try:
                        self.status_callback(current_status)
                    except Exception as e:
                        logging.error(f"Error in network status callback: {e}")
        
        return current_status