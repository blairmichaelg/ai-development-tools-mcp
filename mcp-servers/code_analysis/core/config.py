"""
Configuration Management Module
Provides centralized configuration loading and management.
"""

import os
import yaml
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class CacheConfig:
    """Cache configuration settings."""
    backend: str = "lru"
    maxsize: int = 256
    ttl: int = 3600  # 1 hour in seconds
    redis_url: Optional[str] = None
    memcached_servers: Optional[list] = None


@dataclass
class ToolConfig:
    """Tool execution configuration."""
    timeout: int = 60
    max_workers: int = 4
    batch_size: int = 10
    retry_attempts: int = 3
    retry_delay: float = 1.0


@dataclass
class SecurityConfig:
    """Security configuration."""
    allowed_directories: list = field(default_factory=lambda: [
        os.path.normpath(os.getcwd()),
        os.path.normpath(os.path.expanduser("~/projects")),
        os.path.normpath(os.path.expanduser("~/Documents")),
    ])
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    dangerous_patterns: list = field(default_factory=lambda: [
        'import os', 'import sys', 'import subprocess', 'import shutil',
        'open(', 'file(', 'exec(', 'eval(', '__import__',
        'getattr(', 'setattr(', 'delattr(', 'globals(', 'locals()'
    ])


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    format: str = "json"
    file_path: Optional[str] = None
    max_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5


@dataclass
class ServerConfig:
    """Main server configuration."""
    name: str = "code-analysis-server"
    version: str = "2.0.0"
    show_banner: bool = False
    cache: CacheConfig = field(default_factory=CacheConfig)
    tools: ToolConfig = field(default_factory=ToolConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)


class ConfigManager:
    """Manages configuration loading and access."""
    
    def __init__(self, config_path: Optional[str] = None):
        self._config: Optional[ServerConfig] = None
        self._config_path = config_path or self._find_config_file()
        self.load_config()
    
    def _find_config_file(self) -> Optional[str]:
        """Find configuration file in standard locations."""
        possible_paths = [
            "config.yaml",
            "config.yml", 
            "config.json",
            os.path.expanduser("~/.code-analysis/config.yaml"),
            "/etc/code-analysis/config.yaml"
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def load_config(self) -> None:
        """Load configuration from file and environment variables."""
        # Start with default configuration
        config_dict = {}
        
        # Load from file if exists
        if self._config_path and os.path.exists(self._config_path):
            try:
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    if self._config_path.endswith(('.yaml', '.yml')):
                        file_config = yaml.safe_load(f) or {}
                    else:
                        file_config = json.load(f) or {}
                
                config_dict.update(file_config)
            except Exception as e:
                print(f"Warning: Failed to load config file {self._config_path}: {e}")
        
        # Override with environment variables
        env_overrides = self._load_env_overrides()
        config_dict = self._merge_configs(config_dict, env_overrides)
        
        # Create config object
        self._config = self._create_config_object(config_dict)
    
    def _load_env_overrides(self) -> Dict[str, Any]:
        """Load configuration overrides from environment variables."""
        env_config = {}
        
        # Cache configuration
        if 'CODE_ANALYSIS_CACHE_BACKEND' in os.environ:
            env_config.setdefault('cache', {})['backend'] = os.environ['CODE_ANALYSIS_CACHE_BACKEND']
        
        if 'CODE_ANALYSIS_CACHE_MAXSIZE' in os.environ:
            env_config.setdefault('cache', {})['maxsize'] = int(os.environ['CODE_ANALYSIS_CACHE_MAXSIZE'])
        
        if 'CODE_ANALYSIS_CACHE_TTL' in os.environ:
            env_config.setdefault('cache', {})['ttl'] = int(os.environ['CODE_ANALYSIS_CACHE_TTL'])
        
        if 'CODE_ANALYSIS_REDIS_URL' in os.environ:
            env_config.setdefault('cache', {})['redis_url'] = os.environ['CODE_ANALYSIS_REDIS_URL']
        
        # Tool configuration
        if 'CODE_ANALYSIS_TIMEOUT' in os.environ:
            env_config.setdefault('tools', {})['timeout'] = int(os.environ['CODE_ANALYSIS_TIMEOUT'])
        
        if 'CODE_ANALYSIS_MAX_WORKERS' in os.environ:
            env_config.setdefault('tools', {})['max_workers'] = int(os.environ['CODE_ANALYSIS_MAX_WORKERS'])
        
        # Logging configuration
        if 'CODE_ANALYSIS_LOG_LEVEL' in os.environ:
            env_config.setdefault('logging', {})['level'] = os.environ['CODE_ANALYSIS_LOG_LEVEL']
        
        if 'CODE_ANALYSIS_LOG_FILE' in os.environ:
            env_config.setdefault('logging', {})['file_path'] = os.environ['CODE_ANALYSIS_LOG_FILE']
        
        return env_config
    
    def _merge_configs(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively merge configuration dictionaries."""
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _create_config_object(self, config_dict: Dict[str, Any]) -> ServerConfig:
        """Create ServerConfig object from dictionary."""
        cache_config = CacheConfig(**config_dict.get('cache', {}))
        tools_config = ToolConfig(**config_dict.get('tools', {}))
        security_config = SecurityConfig(**config_dict.get('security', {}))
        logging_config = LoggingConfig(**config_dict.get('logging', {}))
        
        server_config = ServerConfig(
            name=config_dict.get('name', 'code-analysis-server'),
            version=config_dict.get('version', '2.0.0'),
            show_banner=config_dict.get('show_banner', False),
            cache=cache_config,
            tools=tools_config,
            security=security_config,
            logging=logging_config
        )
        
        return server_config
    
    @property
    def config(self) -> ServerConfig:
        """Get the current configuration."""
        if self._config is None:
            raise RuntimeError("Configuration not loaded")
        return self._config
    
    def reload_config(self) -> None:
        """Reload configuration from file."""
        self.load_config()
    
    def save_config(self, path: Optional[str] = None) -> None:
        """Save current configuration to file."""
        if not self._config:
            raise RuntimeError("No configuration to save")
        
        save_path = path or self._config_path or "config.yaml"
        
        # Convert to dictionary
        config_dict = {
            'name': self._config.name,
            'version': self._config.version,
            'show_banner': self._config.show_banner,
            'cache': {
                'backend': self._config.cache.backend,
                'maxsize': self._config.cache.maxsize,
                'ttl': self._config.cache.ttl,
                'redis_url': self._config.cache.redis_url,
                'memcached_servers': self._config.cache.memcached_servers
            },
            'tools': {
                'timeout': self._config.tools.timeout,
                'max_workers': self._config.tools.max_workers,
                'batch_size': self._config.tools.batch_size,
                'retry_attempts': self._config.tools.retry_attempts,
                'retry_delay': self._config.tools.retry_delay
            },
            'security': {
                'allowed_directories': self._config.security.allowed_directories,
                'max_file_size': self._config.security.max_file_size,
                'dangerous_patterns': self._config.security.dangerous_patterns
            },
            'logging': {
                'level': self._config.logging.level,
                'format': self._config.logging.format,
                'file_path': self._config.logging.file_path,
                'max_size': self._config.logging.max_size,
                'backup_count': self._config.logging.backup_count
            }
        }
        
        # Save as YAML by default
        with open(save_path, 'w', encoding='utf-8') as f:
            yaml.dump(config_dict, f, default_flow_style=False, indent=2)


# Global configuration instance
_config_manager: Optional[ConfigManager] = None


def get_config() -> ServerConfig:
    """Get the global configuration instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager.config


def reload_config() -> None:
    """Reload the global configuration."""
    global _config_manager
    if _config_manager is not None:
        _config_manager.reload_config()


# Convenience access to configuration sections
settings = get_config()