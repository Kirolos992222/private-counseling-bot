import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.db.repositories.user_repository import UserRepository
from app.db.repositories.conversation_repository import ConversationRepository
from bson import ObjectId


def main():
    # Create repositories
    user_repo = UserRepository()
    conv_repo = ConversationRepository()

    # Create a test user with a unique email
    import time

    timestamp = int(time.time())
    user_data = {
        "username": f"testuser_{timestamp}",
        "email": f"test{timestamp}@example.com",
    }
    user_id = user_repo.create(user_data)
    print(f"Created user with ID: {user_id}")

    # Create test conversations
    for i in range(3):
        conv_data = {"user_id": user_id, "title": f"Test Conversation {i}"}
        conv_id = conv_repo.create(conv_data)
        print(f"Created conversation {i} with ID: {conv_id}")

    # Check a conversation directly
    conv = conv_repo.conversations.find_one({"_id": ObjectId(conv_id)})
    if conv:
        print(
            f"Direct check conversation user_id: {conv.get('user_id')} (type: {type(conv.get('user_id'))})"
        )
    else:
        print("Could not find conversation by direct lookup")

    # Find all conversations for user
    conversations = conv_repo.find_all(user_id)
    print(f"Found {len(conversations)} conversations")
    for i, conv in enumerate(conversations):
        print(f"Conversation {i}: {conv.get('title')}")


if __name__ == "__main__":
    main()
