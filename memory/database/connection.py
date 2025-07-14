"""MongoDB connection management with dependency injection."""

from typing import Optional, Generator
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from contextlib import contextmanager

from .config import Config
from utils.logging_info import get_logger

logger = get_logger()


class DatabaseManager:
    """Database connection manager."""
    
    def __init__(self):
        self.client: Optional[MongoClient] = None
        self.database: Optional[Database] = None
        self._is_connected = False
        
    def connect(self):
        """Connect to MongoDB."""
        if self._is_connected and self.client is not None:
            return
            
        try:
            self.client = MongoClient(
                Config.MONGODB_URL,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                socketTimeoutMS=5000,
            )
            
            # Test connection
            self.client.admin.command("ping")
            self.database = self.client[Config.DATABASE_NAME]
            self._is_connected = True
            logger.info(f"✅ Connected to MongoDB: {Config.DATABASE_NAME}")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise ConnectionError(f"Database connection failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB: {e}")
            raise
    
    def disconnect(self):
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
            self.client = None
            self.database = None
            self._is_connected = False
            logger.info("🔌 Database disconnected")
    
    def is_connected(self) -> bool:
        """Check if database is connected."""
        return self._is_connected and self.database is not None

    def get_database(self) -> Database:
        """Get database instance, connecting if necessary."""
        if not self.is_connected():
            self.connect()
        return self.database


# Global database manager
db_manager = DatabaseManager()


def get_database() -> Database:
    """Dependency function for FastAPI."""
    return db_manager.get_database()


def close_database_connection():
    """Close the global database connection."""
    global db_manager
    db_manager.disconnect()


@contextmanager
def get_database_context() -> Generator[Database, None, None]:
    """Context manager for database operations."""
    try:
        yield get_database()
    except Exception as e:
        logger.error(f"Database operation failed: {e}")
        raise


if __name__ == "__main__":
    # Test the connection
    try:
        db = get_database()
        print("✅ Database connection test successful!")
        print(f"Database name: {db.name}")
        print(f"Collections: {db.list_collection_names()}")
    except Exception as e:
        print(f"❌ Database connection test failed: {e}")
    finally:
        close_database_connection()
