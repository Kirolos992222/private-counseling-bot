"""MongoDB connection management."""

from typing import Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError


from .config import Config
from utils.logging_info import get_logger

logger = get_logger()


class DatabaseConnection:
    """Singleton database connection manager."""

    _instance: Optional["DatabaseConnection"] = None
    _client: Optional[MongoClient] = None
    _database: Optional[Database] = None

    def __new__(cls) -> "DatabaseConnection":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def connect(self) -> Database:
        """Establish connection to MongoDB."""
        if self._database is not None:
            return self._database

        connection_string = Config.MONGODB_URL
        database_name = Config.DATABASE_NAME

        try:
            self._client = MongoClient(
                connection_string,
                serverSelectionTimeoutMS=5000,  # 5 second timeout
                connectTimeoutMS=5000,
                socketTimeoutMS=5000,
            )

            # Test the connection
            self._client.admin.command("ping")
            logger.info(f"✅ Successfully connected to MongoDB: {database_name}")

            self._database = self._client[database_name]
            return self._database

        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise ConnectionError(f"Could not connect to MongoDB: {e}")
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB: {e}")
            raise

    def disconnect(self):
        """Close the database connection."""
        if self._client:
            self._client.close()
            self._client = None
            self._database = None
            logger.info("🔌 Database connection closed")

    def get_database(self) -> Optional[Database]:
        """Get the current database instance."""
        return self._database


# Global instance
_db_connection = DatabaseConnection()


def get_database() -> Database:
    """Get database instance (creates connection if needed)."""
    return _db_connection.connect()
