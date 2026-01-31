from typing import Any, Optional, Dict
from datetime import datetime, timedelta
import hashlib

class CacheService:
    def __init__(self, ttl_seconds: int = 3600):
        """
        Initialize cache service.
        
        Args:
            ttl_seconds: Time to live for cache entries in seconds
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.ttl_seconds = ttl_seconds
    
    def _generate_key(self, *args) -> str:
        """Generate cache key from arguments."""
        key_str = "_".join(str(arg) for arg in args)
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, *args) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            *args: Arguments to generate cache key
        
        Returns:
            Cached value or None if not found/expired
        """
        key = self._generate_key(*args)
        
        if key not in self.cache:
            return None
        
        entry = self.cache[key]
        
        # Check if expired
        if datetime.now() > entry['expires_at']:
            del self.cache[key]
            return None
        
        return entry['value']
    
    def set(self, value: Any, *args, ttl: Optional[int] = None):
        """
        Set value in cache.
        
        Args:
            value: Value to cache
            *args: Arguments to generate cache key
            ttl: Optional custom TTL in seconds
        """
        key = self._generate_key(*args)
        ttl = ttl or self.ttl_seconds
        
        self.cache[key] = {
            'value': value,
            'created_at': datetime.now(),
            'expires_at': datetime.now() + timedelta(seconds=ttl)
        }
    
    def delete(self, *args):
        """Delete entry from cache."""
        key = self._generate_key(*args)
        self.cache.pop(key, None)
    
    def clear(self):
        """Clear all cache entries."""
        self.cache.clear()
    
    def cleanup_expired(self):
        """Remove all expired entries."""
        now = datetime.now()
        expired_keys = [
            key for key, entry in self.cache.items()
            if now > entry['expires_at']
        ]
        for key in expired_keys:
            del self.cache[key]

# Create global instance
cache_service = CacheService()
