from abc import ABC
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import logging
import redis
import pickle
import os
import time

class BasicVectorstore(ABC):
    _embedding_cache = {}
    _redis = None
    _local_cache = {}  # Fallback for when Redis is unavailable
    
    @classmethod
    def get_redis(cls):
        """Get or initialize Redis connection with exponential backoff retry."""
        if cls._redis is None:
            redis_host = os.getenv("REDIS_HOST", "localhost")
            redis_port = int(os.getenv("REDIS_PORT", 6379))
            redis_password = os.getenv("REDIS_PASSWORD", None)
            max_retries = 3
            retry_count = 0
            
            while retry_count < max_retries:
                try:
                    cls._redis = redis.Redis(
                        host=redis_host, 
                        port=redis_port,
                        password=redis_password,
                        decode_responses=False,
                        socket_timeout=5,  # 5 seconds timeout
                        socket_connect_timeout=5
                    )
                    # Test connection
                    cls._redis.ping()
                    logging.info(f"Successfully connected to Redis at {redis_host}:{redis_port}")
                    break
                except (redis.exceptions.ConnectionError, redis.exceptions.TimeoutError) as e:
                    retry_count += 1
                    wait_time = 2 ** retry_count  # Exponential backoff
                    logging.warning(f"Redis connection attempt {retry_count} failed: {str(e)}. "
                                f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                    
            if cls._redis is None:
                logging.error("Failed to connect to Redis after multiple attempts. Using local cache only.")
                
        return cls._redis

    def __init__(self, directory: str, embedding_name: str):
        self.directory = directory
        self.embedding_name = embedding_name
        self.embedding_function = self._get_embeddings()
        self.vectorstore = self._get_vectorstore()
        
        # Set cache metrics
        self.cache_hits = 0
        self.cache_misses = 0

    def _get_embeddings(self):
        if self.embedding_name not in self._embedding_cache:
            self._embedding_cache[self.embedding_name] = HuggingFaceEmbeddings(model_name=self.embedding_name)
        return self._embedding_cache[self.embedding_name]

    def _get_vectorstore(self):
        start_time = time.time()
        # Create a cache key based on directory and embedding model
        cache_key = f"vectorstore:{self.directory}_{self.embedding_name}"
        
        # Try Redis first (if available)
        redis_client = self.get_redis()
        if redis_client:
            try:
                cached_store = redis_client.get(cache_key)
                if cached_store:
                    try:
                        vectorstore = pickle.loads(cached_store)
                        self.cache_hits += 1
                        logging.info(f"Redis cache hit for {cache_key} ({time.time() - start_time:.2f}s)")
                        return vectorstore
                    except Exception as e:
                        logging.warning(f"Failed to deserialize vectorstore from Redis: {str(e)}")
            except Exception as e:
                logging.warning(f"Redis error when getting vectorstore: {str(e)}")
        
        # If Redis fails or no cache hit, try local memory cache
        if cache_key in self._local_cache:
            self.cache_hits += 1
            logging.info(f"Local cache hit for {cache_key}")
            return self._local_cache[cache_key]
            
        # No cache hit, create a new vectorstore
        self.cache_misses += 1
        logging.info(f"Cache miss for {cache_key}, creating new vectorstore")
        
        try:
            vectorstore = Chroma(persist_directory=self.directory, embedding_function=self.embedding_function)
            
            # Update both caches
            self._local_cache[cache_key] = vectorstore
            
            if redis_client:
                try:
                    # Cache in Redis with expiration (24 hours = 86400 seconds)
                    redis_client.setex(cache_key, 86400, pickle.dumps(vectorstore))
                    logging.info(f"Vectorstore cached in Redis with 24h expiration")
                except Exception as e:
                    logging.warning(f"Failed to cache vectorstore in Redis: {str(e)}")
            
            logging.info(f"Vectorstore created in {time.time() - start_time:.2f}s")
            return vectorstore
        except Exception as e:
            logging.error(f"Error creating vectorstore: {str(e)}")
            raise e
