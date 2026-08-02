"""
Configuration Loader

Loads and manages application configuration from YAML files.
"""

import os
import logging
from typing import Any, Optional, Dict
from pathlib import Path

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
    yaml = None


logger = logging.getLogger(__name__)


class ConfigLoader:
    """
    Configuration loader for YAML-based settings.
    
    Loads configuration from multiple sources with priority:
    1. Environment variables
    2. Config file (config.yaml)
    3. Default values
    """
    
    DEFAULT_CONFIG = {
        "application": {
            "name": "Smart Cabinet Edge",
            "version": "1.0.0",
            "device_id": "CABINET-001",
            "log_level": "INFO",
        },
        "authentication": {
            "session_timeout": 30,
            "max_retry": 3,
            "similarity_threshold": 0.58,
            "liveness_threshold": 0.85,
            "require_mfa": False,
        },
        "relay": {
            "unlock_duration": 3.0,
            "default_channel": 1,
        },
        "database": {
            "path": "data/cabinet.db",
            "backup_path": "data/backups",
            "backup_interval": 3600,
        },
        "camera": {
            "device_id": 0,
            "width": 640,
            "height": 480,
            "fps": 30,
        },
        "rfid": {
            "enabled": True,
        },
        "ai": {
            "detector_model": "models/scrfd.onnx",
            "recognizer_model": "models/arcface.onnx",
            "liveness_model": "models/minifasnet.onnx",
        },
        "security": {
            "encryption_enabled": True,
            "audit_hash_chain": True,
        },
        "network": {
            "backend_url": "http://localhost:8080",
            "sync_interval": 60,
            "offline_mode": True,
        },
    }
    
    def __init__(
        self,
        config_dir: Optional[str] = None,
        config_file: Optional[str] = None
    ):
        """
        Initialize configuration loader.
        
        Args:
            config_dir: Directory containing config files
            config_file: Path to main config file
        """
        if not YAML_AVAILABLE:
            logger.warning("PyYAML not available, using defaults")
        
        if config_dir:
            self._config_dir = Path(config_dir)
        else:
            # Default to config/ relative to project root
            self._config_dir = Path(__file__).parent.parent.parent / "config"
        
        if config_file:
            self._config_file = Path(config_file)
        else:
            self._config_file = self._config_dir / "config.yaml"
        
        self._config: Dict[str, Any] = {}
        self._load()
    
    def _load(self) -> None:
        """Load configuration from file and environment."""
        # Start with defaults
        self._config = self._deep_copy(self.DEFAULT_CONFIG)
        
        # Load from file
        if self._config_file.exists():
            try:
                with open(self._config_file, "r") as f:
                    file_config = yaml.safe_load(f)
                    if file_config:
                        self._merge_config(self._config, file_config)
                logger.info(f"Loaded config from {self._config_file}")
            except Exception as e:
                logger.warning(f"Failed to load config: {e}")
        
        # Override with environment variables
        self._load_env_overrides()
    
    def _load_env_overrides(self) -> None:
        """Load configuration overrides from environment variables."""
        env_prefix = "ADC_"
        
        # Application settings
        if device_id := os.getenv(f"{env_prefix}DEVICE_ID"):
            self._config["application"]["device_id"] = device_id
        
        if log_level := os.getenv(f"{env_prefix}LOG_LEVEL"):
            self._config["application"]["log_level"] = log_level
        
        # Database settings
        if db_path := os.getenv(f"{env_prefix}DB_PATH"):
            self._config["database"]["path"] = db_path
        
        # Authentication settings
        if threshold := os.getenv(f"{env_prefix}SIM_THRESHOLD"):
            try:
                self._config["authentication"]["similarity_threshold"] = float(threshold)
            except ValueError:
                pass
        
        if timeout := os.getenv(f"{env_prefix}SESSION_TIMEOUT"):
            try:
                self._config["authentication"]["session_timeout"] = int(timeout)
            except ValueError:
                pass
        
        # Network settings
        if backend_url := os.getenv(f"{env_prefix}BACKEND_URL"):
            self._config["network"]["backend_url"] = backend_url
        
        if offline := os.getenv(f"{env_prefix}OFFLINE_MODE"):
            self._config["network"]["offline_mode"] = offline.lower() in ("1", "true", "yes")
    
    @staticmethod
    def _deep_copy(d: Dict) -> Dict:
        """Deep copy a dictionary."""
        import copy
        return copy.deepcopy(d)
    
    @staticmethod
    def _merge_config(base: Dict, override: Dict) -> None:
        """Merge override config into base config."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                ConfigLoader._merge_config(base[key], value)
            else:
                base[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value using dot notation.
        
        Args:
            key: Configuration key (e.g., "authentication.similarity_threshold")
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """
        Set a configuration value using dot notation.
        
        Args:
            key: Configuration key
            value: Value to set
        """
        keys = key.split(".")
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get an entire configuration section.
        
        Args:
            section: Section name
            
        Returns:
            Configuration section dictionary
        """
        return self._config.get(section, {})
    
    def save(self) -> bool:
        """
        Save current configuration to file.
        
        Returns:
            True if successful
        """
        try:
            self._config_dir.mkdir(parents=True, exist_ok=True)
            
            with open(self._config_file, "w") as f:
                yaml.dump(self._config, f, default_flow_style=False)
            
            logger.info(f"Config saved to {self._config_file}")
            return True
            
        except Exception as e:
            logger.exception(f"Failed to save config: {e}")
            return False
    
    def reload(self) -> None:
        """Reload configuration from file."""
        self._load()
    
    def to_dict(self) -> Dict[str, Any]:
        """Get entire configuration as dictionary."""
        return self._deep_copy(self._config)
