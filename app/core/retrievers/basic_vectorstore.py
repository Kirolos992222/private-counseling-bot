from abc import ABC
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import logging
import os
import time
import hashlib
import json
from pathlib import Path
from threading import Lock

class BasicVectorstore(ABC):
    _embedding_cache = {}
    _vectorstore_cache = {}  # Memory cache for vectorstores
    _cache_metadata = {}     # Metadata for cache validation
    _cache_lock = Lock()     # Thread safety
    
    # Class-level configuration
    MAX_CACHE_SIZE = 5       # Maximum number of vectorstores to keep in memory
    CACHE_TTL = 3600         # 1 hour TTL for memory cache
    
    def __init__(self, directory: str, embedding_name: str):
        self.cache_hits = 0
        self.cache_misses = 0
        self.directory = directory
        self.embedding_name = embedding_name
        self.cache_key = self._generate_cache_key()
        self.embedding_function = self._get_embeddings()
        self.vectorstore = self._get_vectorstore()

    def _generate_cache_key(self) -> str:
        """Generate a unique cache key based on directory and embedding model"""
        key_string = f"{self.directory}_{self.embedding_name}"
        return hashlib.md5(key_string.encode()).hexdigest()

    def _get_embeddings(self):
        """Cache embedding models in memory"""
        if self.embedding_name not in self._embedding_cache:
            logging.info(f"Loading embedding model: {self.embedding_name}")
            self._embedding_cache[self.embedding_name] = HuggingFaceEmbeddings(
                model_name=self.embedding_name
            )
        return self._embedding_cache[self.embedding_name]

    def _get_directory_hash(self) -> str:
        """Get hash of vectorstore directory contents for cache validation"""
        try:
            db_path = Path(self.directory)
            if not db_path.exists():
                return "empty"
            
            # Get modification times of all files in the directory
            file_times = []
            for file_path in db_path.rglob("*"):
                if file_path.is_file():
                    file_times.append(str(file_path.stat().st_mtime))
            
            # Create hash from all file modification times
            content = "_".join(sorted(file_times))
            return hashlib.md5(content.encode()).hexdigest()
        except Exception as e:
            logging.warning(f"Could not get directory hash: {e}")
            return str(time.time())

    def _is_cache_valid(self) -> bool:
        """Check if cached vectorstore is still valid"""
        with self._cache_lock:
            if self.cache_key not in self._cache_metadata:
                return False
            
            metadata = self._cache_metadata[self.cache_key]
            current_time = time.time()
            
            # Check TTL
            if current_time - metadata['timestamp'] > self.CACHE_TTL:
                logging.info(f"Cache expired for {self.cache_key}")
                return False
            
            # Check if directory contents changed
            current_hash = self._get_directory_hash()
            if current_hash != metadata['directory_hash']:
                logging.info(f"Directory changed for {self.cache_key}")
                return False
            
            return True

    def _cleanup_old_cache(self):
        """Remove old entries if cache is too large"""
        with self._cache_lock:
            if len(self._vectorstore_cache) >= self.MAX_CACHE_SIZE:
                # Remove oldest entry
                oldest_key = min(
                    self._cache_metadata.keys(),
                    key=lambda k: self._cache_metadata[k]['timestamp']
                )
                
                logging.info(f"Removing old cache entry: {oldest_key}")
                del self._vectorstore_cache[oldest_key]
                del self._cache_metadata[oldest_key]

    def _get_vectorstore(self):
        """Get vectorstore with intelligent caching"""
        start_time = time.time()
        
        # Check memory cache first
        if self.cache_key in self._vectorstore_cache and self._is_cache_valid():
            self.cache_hits += 1
            logging.info(f"Memory cache hit for {self.cache_key} ({time.time() - start_time:.3f}s)")
            return self._vectorstore_cache[self.cache_key]
        
        # Cache miss - load from disk
        self.cache_misses += 1
        logging.info(f"Loading vectorstore from disk: {self.directory}")
        
        try:
            # Clean up old cache entries if needed
            self._cleanup_old_cache()
            
            # Create vectorstore
            vectorstore = Chroma(
                persist_directory=self.directory, 
                embedding_function=self.embedding_function
            )
            
            # Cache the vectorstore
            with self._cache_lock:
                self._vectorstore_cache[self.cache_key] = vectorstore
                self._cache_metadata[self.cache_key] = {
                    'timestamp': time.time(),
                    'directory_hash': self._get_directory_hash(),
                    'directory': self.directory,
                    'embedding_name': self.embedding_name
                }
            
            load_time = time.time() - start_time
            logging.info(f"Vectorstore loaded and cached in {load_time:.3f}s")
            
            return vectorstore
            
        except Exception as e:
            logging.error(f"Error loading vectorstore from {self.directory}: {e}")
            raise e

    def get_vectorstore(self):
        """Public method to get the vectorstore"""
        return self.vectorstore
    
    def as_retriever(self, **kwargs):
        """Delegate as_retriever to the underlying vectorstore"""
        if self.vectorstore is None:
            raise ValueError("Vectorstore is not initialized")
        return self.vectorstore.as_retriever(**kwargs)
    
    @classmethod
    def clear_cache(cls):
        """Clear all cached vectorstores"""
        with cls._cache_lock:
            cls._vectorstore_cache.clear()
            cls._cache_metadata.clear()
            logging.info("Cleared all vectorstore caches")
    
    @classmethod
    def get_cache_stats(cls):
        """Get cache statistics"""
        with cls._cache_lock:
            return {
                'cached_vectorstores': len(cls._vectorstore_cache),
                'cache_keys': list(cls._cache_metadata.keys()),
                'total_hits': sum(getattr(vs, 'cache_hits', 0) for vs in cls._vectorstore_cache.values()),
                'total_misses': sum(getattr(vs, 'cache_misses', 0) for vs in cls._vectorstore_cache.values())
            }