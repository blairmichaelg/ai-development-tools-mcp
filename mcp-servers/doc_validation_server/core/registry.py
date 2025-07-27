"""
Validator registry for doc-validation server.

Provides a centralized registry for all validators with 
automatic discovery and dependency management.
"""

import logging
from typing import Dict, List, Type, Optional, Any, Callable
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from .errors import ConfigurationError, DependencyError
from .config import get_config

logger = logging.getLogger(__name__)


@dataclass
class ValidatorInfo:
    """Information about a registered validator."""
    name: str
    validator_class: Type
    description: str
    supported_extensions: List[str]
    dependencies: List[str]
    priority: int = 50
    enabled: bool = True
    
    def __post_init__(self):
        """Validate validator info after initialization."""
        if not self.name:
            raise ConfigurationError("Validator name cannot be empty")
        
        # Note: BaseValidator check moved to avoid import conflicts


# BaseValidator moved to validators package to avoid import conflicts


class ValidatorRegistry:
    """
    Central registry for all validators.
    
    Features:
    - Automatic validator discovery
    - Dependency checking
    - Priority-based ordering
    - Runtime enable/disable
    - Validator factory methods
    """
    
    def __init__(self):
        self._validators: Dict[str, ValidatorInfo] = {}
        self._instances: Dict[str, Any] = {}
        self._auto_discovery_enabled = True
    
    def register_validator(self, 
                         name: str,
                         validator_class: Type,
                         description: str = "",
                         supported_extensions: Optional[List[str]] = None,
                         dependencies: Optional[List[str]] = None,
                         priority: int = 50,
                         enabled: bool = True) -> None:
        """
        Register a validator.
        
        Args:
            name: Unique validator name
            validator_class: Validator class (must inherit from BaseValidator)
            description: Human-readable description
            supported_extensions: List of supported file extensions
            dependencies: List of required dependencies
            priority: Priority for ordering (higher = higher priority)  
            enabled: Whether validator is enabled by default
        """
        if name in self._validators:
            logger.warning(f"Validator '{name}' is already registered, overriding")
        
        # Get extensions from class if not provided
        if supported_extensions is None:
            try:
                # Try to get from class property
                instance = validator_class()
                supported_extensions = instance.supported_extensions
            except Exception:
                supported_extensions = []
        
        validator_info = ValidatorInfo(
            name=name,
            validator_class=validator_class,
            description=description or f"Validator for {name}",
            supported_extensions=supported_extensions or [],
            dependencies=dependencies or [],
            priority=priority,
            enabled=enabled
        )
        
        self._validators[name] = validator_info
        logger.info(f"Registered validator: {name}")
    
    def unregister_validator(self, name: str) -> bool:
        """
        Unregister a validator.
        
        Args:
            name: Validator name to unregister
            
        Returns:
            True if validator was found and removed
        """
        if name in self._validators:
            del self._validators[name]
            
            # Remove cached instance if exists
            if name in self._instances:
                del self._instances[name]
            
            logger.info(f"Unregistered validator: {name}")
            return True
        
        return False
    
    def get_validator(self, name: str, config: Optional[Dict[str, Any]] = None) -> Optional[Any]:
        """
        Get validator instance by name.
        
        Args:
            name: Validator name
            config: Optional configuration for validator instance
            
        Returns:
            Validator instance or None if not found/disabled
        """
        if name not in self._validators:
            logger.warning(f"Validator '{name}' not found in registry")
            return None
        
        validator_info = self._validators[name]
        
        if not validator_info.enabled:
            logger.debug(f"Validator '{name}' is disabled")
            return None
        
        # Check dependencies
        missing_deps = self._check_validator_dependencies(name)
        if missing_deps:
            logger.error(f"Validator '{name}' has missing dependencies: {missing_deps}")
            return None
        
        # Return cached instance if no custom config
        if config is None and name in self._instances:
            return self._instances[name]
        
        # Create new instance
        try:
            instance = validator_info.validator_class(config)
            
            # Cache if no custom config
            if config is None:
                self._instances[name] = instance
            
            logger.debug(f"Created validator instance: {name}")
            return instance
            
        except Exception as e:
            logger.error(f"Error creating validator '{name}': {e}")
            return None
    
    def list_validators(self, enabled_only: bool = True) -> List[ValidatorInfo]:
        """
        List all registered validators.
        
        Args:
            enabled_only: Only return enabled validators
            
        Returns:
            List of validator info objects sorted by priority
        """
        validators = list(self._validators.values())
        
        if enabled_only:
            validators = [v for v in validators if v.enabled]
        
        # Sort by priority (descending) then by name
        validators.sort(key=lambda v: (-v.priority, v.name))
        
        return validators
    
    def get_validators_for_file(self, file_path: str, enabled_only: bool = True) -> List[Any]:
        """
        Get all validators that support the given file.
        
        Args:
            file_path: Path to file
            enabled_only: Only return enabled validators
            
        Returns:
            List of validator instances that support the file
        """
        path = Path(file_path)
        extension = path.suffix.lower()
        
        suitable_validators = []
        
        for validator_info in self.list_validators(enabled_only):
            if extension in [ext.lower() for ext in validator_info.supported_extensions]:
                validator = self.get_validator(validator_info.name)
                if validator:
                    suitable_validators.append(validator)
        
        return suitable_validators
    
    def enable_validator(self, name: str) -> bool:
        """
        Enable a validator.
        
        Args:
            name: Validator name
            
        Returns:
            True if validator was found and enabled
        """
        if name in self._validators:
            self._validators[name].enabled = True
            logger.info(f"Enabled validator: {name}")
            return True
        
        return False
    
    def disable_validator(self, name: str) -> bool:
        """
        Disable a validator.
        
        Args:
            name: Validator name
            
        Returns:
            True if validator was found and disabled
        """
        if name in self._validators:
            self._validators[name].enabled = False
            
            # Remove cached instance
            if name in self._instances:
                del self._instances[name]
            
            logger.info(f"Disabled validator: {name}")
            return True
        
        return False
    
    def validate_file(self, file_path: str, validator_names: Optional[List[str]] = None,
                     **kwargs) -> Dict[str, Any]:
        """
        Validate file using specified validators or auto-detect.
        
        Args:
            file_path: Path to file to validate
            validator_names: Specific validators to use (auto-detect if None)
            **kwargs: Additional parameters passed to validators
            
        Returns:
            Dictionary with validation results from all validators
        """
        results = {
            'file_path': file_path,
            'validators': {},
            'summary': {
                'total_validators': 0,
                'successful_validators': 0,
                'failed_validators': 0,
                'overall_success': True
            }
        }
        
        # Determine validators to use
        if validator_names:
            validators = []
            for name in validator_names:
                validator = self.get_validator(name)
                if validator:
                    validators.append(validator)
                else:
                    logger.warning(f"Requested validator '{name}' not available")
        else:
            validators = self.get_validators_for_file(file_path)
        
        if not validators:
            logger.warning(f"No suitable validators found for file: {file_path}")
            return results
        
        # Run validation with each validator
        for validator in validators:
            try:
                validator_result = validator.validate(file_path, **kwargs)
                results['validators'][validator.name] = validator_result
                results['summary']['successful_validators'] += 1
                
            except Exception as e:
                logger.error(f"Validator '{validator.name}' failed: {e}")
                results['validators'][validator.name] = {
                    'success': False,
                    'error': str(e),
                    'error_type': type(e).__name__
                }
                results['summary']['failed_validators'] += 1
                results['summary']['overall_success'] = False
        
        results['summary']['total_validators'] = len(validators)
        
        return results
    
    def auto_discover_validators(self) -> int:
        """
        Automatically discover and register validators.
        
        Returns:
            Number of validators discovered and registered
        """
        if not self._auto_discovery_enabled:
            return 0
        
        discovered_count = 0
        
        try:
            # Import and register built-in validators
            from ..validators.markdown_validator import MarkdownValidator
            from ..validators.rst_validator import RSTValidator
            
            # Register discovered validators
            validators_to_register = [
                ('markdown', MarkdownValidator, 'Markdown document validator', ['.md', '.markdown']),
                ('rst', RSTValidator, 'reStructuredText document validator', ['.rst', '.txt']),
            ]
            
            for name, validator_class, description, extensions in validators_to_register:
                if name not in self._validators:
                    self.register_validator(
                        name=name,
                        validator_class=validator_class,
                        description=description,
                        supported_extensions=extensions
                    )
                    discovered_count += 1
            
            logger.info(f"Auto-discovered {discovered_count} validators")
            
        except ImportError as e:
            logger.warning(f"Some validators could not be imported: {e}")
        except Exception as e:
            logger.error(f"Error during validator auto-discovery: {e}")
        
        return discovered_count
    
    def _check_validator_dependencies(self, name: str) -> List[str]:
        """
        Check dependencies for a validator.
        
        Args:
            name: Validator name
            
        Returns:
            List of missing dependencies
        """
        if name not in self._validators:
            return []
        
        validator_info = self._validators[name]
        missing_deps = []
        
        # Check declared dependencies
        for dep in validator_info.dependencies:
            try:
                __import__(dep)
            except ImportError:
                missing_deps.append(dep)
        
        # Check validator's own dependency check method
        try:
            temp_instance = validator_info.validator_class()
            validator_missing = temp_instance.check_dependencies()
            missing_deps.extend(validator_missing)
        except Exception:
            # If we can't create instance, assume dependencies are missing
            pass
        
        return list(set(missing_deps))  # Remove duplicates
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """Get statistics about the validator registry."""
        total_validators = len(self._validators)
        enabled_validators = len([v for v in self._validators.values() if v.enabled])
        
        # Group by supported extensions
        extension_support = {}
        for validator_info in self._validators.values():
            for ext in validator_info.supported_extensions:
                if ext not in extension_support:
                    extension_support[ext] = []
                extension_support[ext].append(validator_info.name)
        
        return {
            'total_validators': total_validators,
            'enabled_validators': enabled_validators,
            'disabled_validators': total_validators - enabled_validators,
            'cached_instances': len(self._instances),
            'extension_support': extension_support,
            'auto_discovery_enabled': self._auto_discovery_enabled
        }


# Global registry instance
_global_registry: Optional[ValidatorRegistry] = None


def get_registry() -> ValidatorRegistry:
    """Get the global validator registry."""
    global _global_registry
    
    if _global_registry is None:
        _global_registry = ValidatorRegistry()
        # Auto-discover validators on first access
        _global_registry.auto_discover_validators()
    
    return _global_registry


def register_validator(*args, **kwargs) -> None:
    """Register a validator with the global registry."""
    registry = get_registry()
    registry.register_validator(*args, **kwargs)


def get_validator(name: str, config: Optional[Dict[str, Any]] = None) -> Optional[Any]:
    """Get a validator from the global registry."""
    registry = get_registry()
    return registry.get_validator(name, config)


def validate_file(file_path: str, validator_names: Optional[List[str]] = None, **kwargs) -> Dict[str, Any]:
    """Validate a file using the global registry."""
    registry = get_registry()
    return registry.validate_file(file_path, validator_names, **kwargs)