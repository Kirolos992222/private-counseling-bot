#!/usr/bin/env python3
"""
Counselling Bot Main Application

This script provides an interactive interface for the counselling bot,
allowing users to ask questions about educational programs and get
personalized recommendations.
"""

import sys
import os
from typing import Dict, Any

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.workflow import WorkFlow
from src.models import State


class CounsellingBotApp:
    """Main application class for the counselling bot."""
    
    def __init__(self):
        """Initialize the counselling bot application."""
        self.workflow = None
        self._initialize_workflow()
    
    def _initialize_workflow(self):
        """Initialize the workflow with error handling."""
        try:
            print("🔧 Initializing counselling bot...")
            self.workflow = WorkFlow()
            print("✅ Bot initialized successfully!")
        except Exception as e:
            print(f"❌ Error initializing bot: {e}")
            sys.exit(1)
    
    def _create_initial_state(self, query: str) -> Dict[str, Any]:
        """Create properly initialized state for the workflow."""
        return {
            "query": query,
            "messages": [],
            "query_type": None,
            "content": None
        }
    
    def _extract_response(self, result: Dict[str, Any]) -> str:
        """Extract the response from workflow result."""
        try:
            if result and "messages" in result and result["messages"]:
                # Get the latest message
                latest_message = result["messages"][-1]
                
                # Handle different message formats
                if hasattr(latest_message, 'content'):
                    return latest_message.content
                elif isinstance(latest_message, dict) and "content" in latest_message:
                    return latest_message["content"]
                elif isinstance(latest_message, str):
                    return latest_message
                else:
                    return str(latest_message)
            else:
                return "I'm sorry, I couldn't process your request properly."
        except Exception as e:
            return f"Error extracting response: {str(e)}"
    
    def process_query(self, query: str) -> str:
        """Process a user query through the workflow."""
        try:
            print("⏳ Processing your request...")
            
            # Create initial state
            initial_state = self._create_initial_state(query)
            
            # Run the workflow
            result = self.workflow.run(query)
            
            # Extract response
            response = self._extract_response(result)
            return response
            
        except Exception as e:
            error_msg = f"Error processing query: {str(e)}"
            print(f"❌ {error_msg}")
            return "I apologize, but I encountered an error while processing your request. Please try again."
    
    def display_welcome_message(self):
        """Display welcome message and instructions."""
        print("="*60)
        print("🎓 Welcome to the Educational Counselling Bot! 🎓")
        print("="*60)
        print()
        print("I can help you with:")
        print("  • General questions about education")
        print("  • Program selection and recommendations")
        print("  • Information about different degree types")
        print("  • Academic guidance and advice")
        print()
        print("Commands:")
        print("  • Type your question and press Enter")
        print("  • Type 'help' for more information")
        print("  • Type 'exit', 'quit', or 'q' to end the session")
        print("  • Press Ctrl+C to force quit")
        print()
        print("="*60)
    
    def display_help(self):
        """Display help information."""
        print("\n📚 Help Information:")
        print("-" * 30)
        print("Example questions you can ask:")
        print("  • 'What MBA programs are available?'")
        print("  • 'Tell me about Master's degrees'")
        print("  • 'I want to study business, what are my options?'")
        print("  • 'What's the difference between MSc and Master?'")
        print()
        print("The bot will classify your question and provide relevant information.")
        print("For program selection queries, it will search through available programs.")
    
    def run(self):
        """Run the main application loop."""
        self.display_welcome_message()
        
        while True:
            try:
                # Get user input
                user_input = input("\n👤 You: ").strip()
                
                # Handle empty input
                if not user_input:
                    print("Please enter a question or type 'help' for assistance.")
                    continue
                
                # Handle exit commands
                if user_input.lower() in ['exit', 'quit', 'q', 'bye']:
                    print("\n🤖 Bot: Thank you for using the Educational Counselling Bot. Goodbye! 👋")
                    break
                
                # Handle help command
                if user_input.lower() in ['help', 'h', '?']:
                    self.display_help()
                    continue
                
                # Process the query
                response = self.process_query(user_input)
                print(f"\n🤖 Bot: {response}")
                
            except KeyboardInterrupt:
                print("\n\n🤖 Bot: Session terminated by user. Goodbye! 👋")
                break
            except EOFError:
                print("\n\n🤖 Bot: Session ended. Goodbye! 👋")
                break
            except Exception as e:
                print(f"\n❌ Unexpected error: {str(e)}")
                print("The bot will continue running. Please try again.")


def main():
    """Main entry point of the application."""
    try:
        app = CounsellingBotApp()
        app.run()
    except KeyboardInterrupt:
        print("\n\nProgram interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()