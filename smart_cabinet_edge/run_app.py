"""
Smart Cabinet Edge Controller

Main entry point for the Smart Cabinet application.
"""

import sys
import os
import logging
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def setup_logging(log_level: str = "INFO") -> None:
    """Set up application logging."""
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("smart_cabinet.log")
        ]
    )


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Smart Cabinet Edge Controller"
    )
    
    parser.add_argument(
        "--mock-hal",
        action="store_true",
        help="Use mock hardware (no real hardware required)"
    )
    
    parser.add_argument(
        "--health-check",
        action="store_true",
        help="Run health check and exit"
    )
    
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level"
    )
    
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to configuration file"
    )
    
    return parser.parse_args()


class ApplicationController:
    """
    Main application controller.
    
    Manages the application lifecycle and dependency injection.
    """
    
    def __init__(self, mock_mode: bool = False):
        """
        Initialize application controller.
        
        Args:
            mock_mode: Use mock hardware
        """
        self._mock_mode = mock_mode
        self._logger = logging.getLogger(__name__)
        
        self._hal = None
        self._db = None
        self._config = None
        self._main_window = None
    
    def initialize(self) -> bool:
        """
        Initialize the application.
        
        Returns:
            True if successful
        """
        self._logger.info("Initializing Smart Cabinet Edge Controller...")
        
        try:
            # Load configuration
            self._initialize_config()
            
            # Initialize database
            self._initialize_database()
            
            # Initialize hardware
            self._initialize_hardware()
            
            self._logger.info("Initialization complete")
            return True
            
        except Exception as e:
            self._logger.exception(f"Initialization failed: {e}")
            return False
    
    def _initialize_config(self) -> None:
        """Initialize configuration."""
        from infrastructure.config.config_loader import ConfigLoader
        
        self._config = ConfigLoader()
        self._logger.info("Configuration loaded")
    
    def _initialize_database(self) -> None:
        """Initialize database."""
        from infrastructure.database.connection import DatabaseConnection
        
        db_path = self._config.get("database.path", "data/cabinet.db")
        
        # Create data directory
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        
        self._db = DatabaseConnection(db_path=db_path)
        
        if not self._db.initialize():
            raise RuntimeError("Database initialization failed")
        
        self._logger.info("Database initialized")
    
    def _initialize_hardware(self) -> None:
        """Initialize hardware abstraction layer."""
        from hardware.hal_manager import HALManager
        
        self._hal = HALManager(mock_mode=self._mock_mode)
        
        if not self._hal.initialize():
            self._logger.warning("Hardware initialization had issues (non-fatal in mock mode)")
        
        self._logger.info("Hardware layer initialized")
    
    def run_health_check(self) -> dict:
        """
        Run system health check.
        
        Returns:
            Health check results
        """
        results = {
            "status": "ok",
            "components": {}
        }
        
        # Check database
        try:
            if self._db and self._db.is_initialized:
                results["components"]["database"] = "ok"
            else:
                results["components"]["database"] = "not_initialized"
                results["status"] = "degraded"
        except Exception as e:
            results["components"]["database"] = f"error: {e}"
            results["status"] = "error"
        
        # Check hardware
        if self._hal:
            hal_status = self._hal.health_check()
            results["components"]["hardware"] = hal_status
        else:
            results["components"]["hardware"] = "not_initialized"
            results["status"] = "degraded"
        
        # Check AI components
        results["components"]["ai"] = "ok (mock mode)"
        
        return results
    
    def shutdown(self) -> None:
        """Shutdown the application."""
        self._logger.info("Shutting down...")
        
        if self._hal:
            self._hal.shutdown()
        
        if self._db:
            self._db.shutdown()
        
        self._logger.info("Shutdown complete")
    
    def run_gui(self) -> None:
        """Run the GUI application."""
        from PySide6.QtWidgets import QApplication
        from ui.main_window import MainWindow
        
        app = QApplication(sys.argv)
        app.setApplicationName("Smart Cabinet")
        app.setOrganizationName("Smart Cabinet Team")
        
        window = MainWindow(self)
        window.show()
        
        self._main_window = window
        
        sys.exit(app.exec())
    
    def run_cli(self) -> None:
        """Run CLI mode (non-interactive)."""
        self._logger.info("Running in CLI mode")
        print("Smart Cabinet Edge Controller - CLI Mode")
        print("Use --help for options")


def main() -> int:
    """Main entry point."""
    args = parse_args()
    
    # Set up logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("Smart Cabinet Edge Controller starting...")
    logger.info(f"Mock mode: {args.mock_hal}")
    
    # Create controller
    controller = ApplicationController(mock_mode=args.mock_hal)
    
    if not controller.initialize():
        logger.error("Failed to initialize application")
        return 1
    
    try:
        if args.health_check:
            # Run health check
            results = controller.run_health_check()
            print("\n=== Health Check Results ===")
            print(f"Status: {results['status']}")
            print("\nComponents:")
            for name, status in results["components"].items():
                print(f"  {name}: {status}")
            return 0 if results["status"] == "ok" else 1
        
        else:
            # Run GUI
            controller.run_gui()
            
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        controller.shutdown()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
