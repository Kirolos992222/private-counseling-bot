#!/usr/bin/env python
"""
Test script to verify Redis caching for vectorstores
"""

import os
import logging
import sys
import time

# Add the project root directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.retrievers.basic_vectorstore import BasicVectorstore

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


def test_redis_caching():
    """Test the Redis caching functionality for vectorstores"""
    logging.info("Testing Redis vectorstore caching...")

    # Set test environment variables if not already set
    os.environ.setdefault("REDIS_HOST", "localhost")
    os.environ.setdefault("REDIS_PORT", "6379")

    # Directory path for the test vectorstore
    test_dir = "./data/vector_store/test_cache"
    embedding_name = "sentence-transformers/all-MiniLM-L6-v2"

    # First access should be a cache miss
    start_time = time.time()
    logging.info("Creating first vectorstore instance (should be a cache miss)...")
    vs1 = BasicVectorstore(test_dir, embedding_name)
    first_access_time = time.time() - start_time
    logging.info(f"First access took {first_access_time:.2f} seconds")

    # Second access should be a cache hit
    start_time = time.time()
    logging.info("Creating second vectorstore instance (should be a cache hit)...")
    vs2 = BasicVectorstore(test_dir, embedding_name)
    second_access_time = time.time() - start_time
    logging.info(f"Second access took {second_access_time:.2f} seconds")

    # Print cache stats if available
    if hasattr(vs2, "cache_hits") and hasattr(vs2, "cache_misses"):
        logging.info(f"Cache hits: {vs2.cache_hits}, Cache misses: {vs2.cache_misses}")

    # Check if the cache is working
    if second_access_time < first_access_time:
        logging.info(
            "Redis cache is working! Second access was faster than first access."
        )
    else:
        logging.warning(
            "Redis cache might not be working properly. Check your Redis connection."
        )

    # Try to ping Redis directly
    try:
        redis_client = BasicVectorstore.get_redis()
        redis_ping = redis_client.ping()
        logging.info(f"Redis ping successful: {redis_ping}")
    except Exception as e:
        logging.error(f"Redis ping failed: {str(e)}")


if __name__ == "__main__":
    test_redis_caching()
