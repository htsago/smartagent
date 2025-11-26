"""
Factory for creating security guard instances.
Implements the Factory Pattern for instantiating different guard types.
"""
import logging
from typing import Dict, Type, Optional

from guards.aporia_guard import AporiaGuard
from guards.base_guard import BaseGuard
from guards.enkrypt_guard import EnkryptGuard
from guards.lakera_guard import LakeraGuard
from guards.pangea_guard import PangeaGuard
from guards.nvidia_nemo_guard import NemoGuard

logger = logging.getLogger(__name__)

class GuardFactory:
    _registry: Dict[str, Type[BaseGuard]] = {
        'lakera': LakeraGuard,
        'aporia': AporiaGuard, 
        'pangea': PangeaGuard,
        'enkrypt': EnkryptGuard,
        'nemo': NemoGuard
    }

    _instances: Dict[str, BaseGuard] = {}
    
    @classmethod
    def create_guard(cls, guard_type: str) -> Optional[BaseGuard]:
        """
        Create or return a cached instance of the specified guard type.
        
        Args:
            guard_type: Type of guard to create
            
        Returns:
            Instance of the requested guard, or None if type is not supported
        """
        guard_type = guard_type.lower()
        
        # Return cached instance if available
        if guard_type in cls._instances:
            return cls._instances[guard_type]
        
        # Create new instance if type is registered
        if guard_type in cls._registry:
            guard_class = cls._registry[guard_type]
            instance = guard_class()
            
            # Only cache the instance if it's properly configured
            if instance.is_configured:
                cls._instances[guard_type] = instance
                return instance
            else:
                logger.warning(f"{guard_type} guard is not properly configured")
                return None
        else:
            logger.warning(f"Unknown guard type: {guard_type}")
            return None
    
    @classmethod
    def get_available_guard_types(cls) -> list[str]:
        """
        Get a list of all registered guard types.
        
        Returns:
            List of guard type names
        """
        return list(cls._registry.keys())
        
    @classmethod
    async def close_all_sessions(cls):
        """Close all guard sessions when application shuts down."""
        for guard_type, guard in cls._instances.items():
            # Only call close_session if it exists in the class
            if hasattr(guard.__class__, 'close_session'):
                await guard.__class__.close_session()
