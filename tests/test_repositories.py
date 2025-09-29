import unittest
from pymongo import MongoClient
from app.db.repositories.conversation_repository import ConversationRepository
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.message_repository import MessageRepository
from app.db.schemas import User, Conversation, Message
from bson import ObjectId
from datetime import datetime, timezone


class TestDatabaseRepositories(unittest.TestCase):
    """Test cases for database repositories."""

    @classmethod
    def setUpClass(cls):
        """Set up test database connection."""
        # Use a test database (adjust connection string as needed)
        cls.client = MongoClient(
            "mongodb://localhost:27017/", serverSelectionTimeoutMS=5000
        )
        cls.test_db = cls.client["test_counselling_bot"]
        # Make sure to clear any leftover data
        cls.test_db.users.delete_many({})
        cls.test_db.conversations.delete_many({})
        cls.test_db.messages.delete_many({})
        # Initialize repositories
        cls.user_repo = UserRepository(cls.test_db)
        cls.conversation_repo = ConversationRepository(cls.test_db)
        cls.message_repo = MessageRepository(cls.test_db)

    @classmethod
    def tearDownClass(cls):
        """Clean up test database."""
        cls.client.drop_database("test_counselling_bot")
        cls.client.close()

    def setUp(self):
        """Set up before each test."""
        # Clear collections
        self.test_db.conversations.delete_many({})
        self.test_db.users.delete_many({})
        self.test_db.messages.delete_many({})

    # User Repository Tests
    def test_user_create(self):
        """Test creating a user."""
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)
        self.assertIsNotNone(user_id)
        self.assertIsInstance(user_id, str)

    def test_user_find_by_id(self):
        """Test finding a user by ID."""
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)
        user = self.user_repo.find_by_id(user_id)
        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "testuser")
        self.assertEqual(user["email"], "test@example.com")

    def test_user_find_by_email(self):
        """Test finding a user by email."""
        user_data = {"username": "testuser", "email": "test@example.com"}
        self.user_repo.create(user_data)
        user = self.user_repo.find_by_email("test@example.com")
        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "testuser")

    def test_user_update(self):
        """Test updating a user."""
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)
        update_data = {"username": "updateduser"}
        result = self.user_repo.update(user_id, update_data)
        self.assertTrue(result)
        updated_user = self.user_repo.find_by_id(user_id)
        self.assertEqual(updated_user["username"], "updateduser")

    def test_user_delete(self):
        """Test deleting a user."""
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)
        result = self.user_repo.delete(user_id)
        self.assertTrue(result)
        user = self.user_repo.find_by_id(user_id)
        self.assertIsNone(user)

    # Conversation Repository Tests
    def test_conversation_create(self):
        """Test creating a conversation."""
        # First create a user
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)
        self.assertIsNotNone(conv_id)

    def test_conversation_find_by_id(self):
        """Test finding a conversation by ID."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)
        self.assertIsNotNone(user_id, "User creation failed")

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)
        self.assertIsNotNone(conv_id, "Conversation creation failed")

        conv = self.conversation_repo.find_by_id(conv_id)
        self.assertIsNotNone(conv, f"Conversation not found with ID: {conv_id}")
        self.assertEqual(conv["title"], "Test Conversation")

    def test_conversation_find_all(self):
        """Test finding all conversations for a user."""
        # Create user
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)
        self.assertIsNotNone(user_id, "User creation failed")

        # Create multiple conversations
        for i in range(3):
            conv_data = {"user_id": user_id, "title": f"Test Conversation {i}"}
            conv_id = self.conversation_repo.create(conv_data)
            self.assertIsNotNone(conv_id, f"Failed to create conversation {i}")

        # Get all conversations
        conversations = self.conversation_repo.find_all(user_id)
        self.assertIsInstance(conversations, list)
        self.assertEqual(len(conversations), 3)

    def test_conversation_update(self):
        """Test updating a conversation."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        update_data = {"title": "Updated Title"}
        result = self.conversation_repo.update(str(conv_id), update_data)
        self.assertTrue(result)

    def test_conversation_delete(self):
        """Test deleting a conversation."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        result = self.conversation_repo.delete(str(conv_id))
        self.assertTrue(result)
        conv = self.conversation_repo.find_by_id(str(conv_id))
        self.assertIsNone(conv)

    def test_conversation_update_title(self):
        """Test updating conversation title."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        result = self.conversation_repo.update_title(str(conv_id), "New Title")
        self.assertTrue(result)

    def test_conversation_update_excluded_ids(self):
        """Test updating conversation excluded_ids."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        result = self.conversation_repo.update_excluded_ids(
            str(conv_id), ["id1", "id2"]
        )
        self.assertTrue(result)

    def test_conversation_increment_message_count(self):
        """Test incrementing message count."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        result = self.conversation_repo.increment_message_count(str(conv_id))
        self.assertTrue(result)

    # Message Repository Tests
    def test_message_create(self):
        """Test creating a message."""
        # First create a user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)
        self.assertIsNotNone(user_id, "User creation failed")

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)
        self.assertIsNotNone(conv_id, "Conversation creation failed")

        # Create a message
        message_data = {
            "conversation_id": conv_id,
            "role": "user",
            "content": "Hello, this is a test message.",
        }
        message_id = self.message_repo.create(message_data)
        self.assertIsNotNone(message_id)
        self.assertIsInstance(message_id, str)

    def test_message_find_by_id(self):
        """Test finding a message by ID."""
        # Create user, conversation and message
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        message_data = {
            "conversation_id": conv_id,
            "role": "user",
            "content": "Hello, this is a test message.",
        }
        message_id = self.message_repo.create(message_data)
        self.assertIsNotNone(message_id)

        # Find the message by ID
        message = self.message_repo.find_by_id(message_id)
        self.assertIsNotNone(message)
        self.assertEqual(message["content"], "Hello, this is a test message.")
        self.assertEqual(message["role"], "user")

    def test_message_find_all(self):
        """Test finding all messages for a conversation."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        # Create multiple messages
        messages = [
            {
                "conversation_id": conv_id,
                "role": "user",
                "content": "Hello, how are you?",
            },
            {
                "conversation_id": conv_id,
                "role": "assistant",
                "content": "I'm doing well, thank you for asking.",
            },
            {
                "conversation_id": conv_id,
                "role": "user",
                "content": "Can you help me with something?",
            },
        ]

        for msg in messages:
            msg_id = self.message_repo.create(msg)
            self.assertIsNotNone(msg_id)

        # Find all messages for the conversation
        conversation_messages = self.message_repo.find_all(conv_id)
        self.assertEqual(len(conversation_messages), 3)

        # Check if messages are sorted by timestamp
        self.assertEqual(conversation_messages[0]["role"], "user")
        self.assertEqual(conversation_messages[1]["role"], "assistant")
        self.assertEqual(conversation_messages[2]["role"], "user")

    def test_message_update(self):
        """Test updating a message."""
        # Create user, conversation and message
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        message_data = {
            "conversation_id": conv_id,
            "role": "user",
            "content": "Original content",
        }
        message_id = self.message_repo.create(message_data)

        # Update the message
        update_data = {"content": "Updated content"}
        result = self.message_repo.update(message_id, update_data)
        self.assertTrue(result)

        # Verify the update
        updated_message = self.message_repo.find_by_id(message_id)
        self.assertEqual(updated_message["content"], "Updated content")

    def test_message_delete(self):
        """Test deleting a message."""
        # Create user, conversation and message
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        message_data = {
            "conversation_id": conv_id,
            "role": "user",
            "content": "Message to delete",
        }
        message_id = self.message_repo.create(message_data)

        # Delete the message
        result = self.message_repo.delete(message_id)
        self.assertTrue(result)

        # Verify the message is deleted
        deleted_message = self.message_repo.find_by_id(message_id)
        self.assertIsNone(deleted_message)

    def test_message_update_content(self):
        """Test updating message content specifically."""
        # Create user, conversation and message
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        message_data = {
            "conversation_id": conv_id,
            "role": "user",
            "content": "Original content",
        }
        message_id = self.message_repo.create(message_data)

        # Update content specifically
        result = self.message_repo.update_content(
            message_id, "Updated content via method"
        )
        self.assertTrue(result)

        # Verify the update
        updated_message = self.message_repo.find_by_id(message_id)
        self.assertEqual(updated_message["content"], "Updated content via method")

    def test_message_update_summary(self):
        """Test updating message summary."""
        # Create user, conversation and message
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        message_data = {
            "conversation_id": conv_id,
            "role": "user",
            "content": "This is a long message that needs a summary",
        }
        message_id = self.message_repo.create(message_data)

        # Update the summary
        result = self.message_repo.update_summary(message_id, "Short summary")
        self.assertTrue(result)

        # Verify the update
        updated_message = self.message_repo.find_by_id(message_id)
        self.assertEqual(updated_message["summary"], "Short summary")

    def test_message_update_rewritten_query(self):
        """Test updating message rewritten query."""
        # Create user, conversation and message
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        message_data = {
            "conversation_id": conv_id,
            "role": "user",
            "content": "Find me information",
        }
        message_id = self.message_repo.create(message_data)

        # Update the rewritten query
        result = self.message_repo.update_rewritten_query(
            message_id, "Find comprehensive information about topic X"
        )
        self.assertTrue(result)

        # Verify the update
        updated_message = self.message_repo.find_by_id(message_id)
        self.assertEqual(
            updated_message["rewritten_query"],
            "Find comprehensive information about topic X",
        )

    def test_message_count(self):
        """Test counting messages in a conversation."""
        # Create user and conversation
        user_data = {"username": "testuser", "email": "test@example.com"}
        user_id = self.user_repo.create(user_data)

        conv_data = {"user_id": user_id, "title": "Test Conversation"}
        conv_id = self.conversation_repo.create(conv_data)

        # Create multiple messages
        for i in range(5):
            message_data = {
                "conversation_id": conv_id,
                "role": "user" if i % 2 == 0 else "assistant",
                "content": f"Message {i}",
            }
            self.message_repo.create(message_data)

        # Count messages
        count = self.message_repo.count_messages(conv_id)
        self.assertEqual(count, 5)


if __name__ == "__main__":
    unittest.main()
