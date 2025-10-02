from abc import ABC
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import logging
import time
import hashlib
from pathlib import Path

from threading import Lock
import chromadb
from app.config.vectorstore_config import VectorStoreConfig


class BasicVectorstore(ABC):
    _embedding_cache = {}
    _vectorstore_cache = {}  # Memory cache for vectorstores
    _cache_metadata = {}  # Metadata for cache validation
    _cache_lock = Lock()  # Thread safety

    # Class-level configuration
    MAX_CACHE_SIZE = 5  # Maximum number of vectorstores to keep in memory
    CACHE_TTL = 3600  # 1 hour TTL for memory cache

    def __init__(self, collection_name: str, embedding_name: str):
        self.cache_hits = 0
        self.cache_misses = 0
        self.collection_name = collection_name
        self.embedding_name = embedding_name
        self.cache_key = self._generate_cache_key()
        self.embedding_function = self._get_embeddings()
        self.vectorstore = self._get_vectorstore()

    def _generate_cache_key(self) -> str:
        """Generate a unique cache key based on collection name and embedding model"""
        key_string = f"{self.collection_name}_{self.embedding_name}"
        return hashlib.md5(key_string.encode()).hexdigest()

    def _get_embeddings(self):
        """Cache embedding models in memory"""
        if self.embedding_name not in self._embedding_cache:
            logging.info(f"Loading embedding model: {self.embedding_name}")
            self._embedding_cache[self.embedding_name] = HuggingFaceEmbeddings(
                model_name=self.embedding_name
            )
        return self._embedding_cache[self.embedding_name]

    def _get_chroma_client(self):
        """Get Chroma client connected to server"""
        try:
            client = chromadb.HttpClient(
                host=VectorStoreConfig.CHROMA_HOST, port=VectorStoreConfig.CHROMA_PORT
            )
            # Test connection
            client.heartbeat()
            return client
        except Exception as e:
            logging.error(
                f"Failed to connect to Chroma server at {VectorStoreConfig.CHROMA_HOST}:{VectorStoreConfig.CHROMA_PORT}: {e}"
            )
            raise ConnectionError(f"Chroma server connection failed: {e}")

    def _get_collection_metadata(self):
        """Get collection metadata for cache validation"""
        try:
            client = self._get_chroma_client()
            collection = client.get_collection(name=self.collection_name)
            count = collection.count()
            metadata = collection.metadata or {}

            # Create a hash from count and metadata for change detection
            content = f"{count}_{str(sorted(metadata.items()))}"
            return hashlib.md5(content.encode()).hexdigest()
        except Exception as e:
            logging.warning(f"Could not get collection metadata: {e}")
            return str(time.time())

    def _is_cache_valid(self) -> bool:
        """Check if cached vectorstore is still valid"""
        with self._cache_lock:
            if self.cache_key not in self._cache_metadata:
                return False

            metadata = self._cache_metadata[self.cache_key]
            current_time = time.time()

            # Check TTL
            if current_time - metadata["timestamp"] > self.CACHE_TTL:
                logging.info(f"Cache expired for {self.cache_key}")
                return False

            # Check if collection changed
            current_hash = self._get_collection_metadata()
            if current_hash != metadata["collection_hash"]:
                logging.info(f"Collection changed for {self.cache_key}")
                return False

            return True

    def _cleanup_old_cache(self):
        """Remove old entries if cache is too large"""
        with self._cache_lock:
            if len(self._vectorstore_cache) >= self.MAX_CACHE_SIZE:
                # Remove oldest entry
                oldest_key = min(
                    self._cache_metadata.keys(),
                    key=lambda k: self._cache_metadata[k]["timestamp"],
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
            logging.info(
                f"Memory cache hit for {self.cache_key} ({time.time() - start_time:.3f}s)"
            )
            return self._vectorstore_cache[self.cache_key]

        # Cache miss - connect to server
        self.cache_misses += 1
        logging.info(f"Connecting to Chroma collection: {self.collection_name}")

        try:
            # Clean up old cache entries if needed
            self._cleanup_old_cache()

            # Get Chroma client and verify collection exists
            client = self._get_chroma_client()

            try:
                collection = client.get_collection(name=self.collection_name)
            except Exception:
                raise ValueError(
                    f"Collection '{self.collection_name}' does not exist on Chroma server"
                )

            # Create vectorstore connected to server collection
            vectorstore = Chroma(
                client=client,
                collection_name=self.collection_name,
                embedding_function=self.embedding_function,
            )
            logging.info(f"Connected to collection: {self.collection_name}")

            # Cache the vectorstore
            with self._cache_lock:
                self._vectorstore_cache[self.cache_key] = vectorstore
                self._cache_metadata[self.cache_key] = {
                    "timestamp": time.time(),
                    "collection_hash": self._get_collection_metadata(),
                    "collection_name": self.collection_name,
                    "embedding_name": self.embedding_name,
                }

            load_time = time.time() - start_time
            logging.info(f"Vectorstore connected and cached in {load_time:.3f}s")

            return vectorstore

        except Exception as e:
            logging.error(f"Error connecting to collection {self.collection_name}: {e}")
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
                "cached_vectorstores": len(cls._vectorstore_cache),
                "cache_keys": list(cls._cache_metadata.keys()),
                "total_hits": sum(
                    getattr(vs, "cache_hits", 0)
                    for vs in cls._vectorstore_cache.values()
                ),
                "total_misses": sum(
                    getattr(vs, "cache_misses", 0)
                    for vs in cls._vectorstore_cache.values()
                ),
            }
